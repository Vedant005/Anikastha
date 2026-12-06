import asyncio
import logging
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import get_settings
from app.review_engine.llm_factory import LLMFactory
from app.review_engine.prompts.code_security import (
    CODE_SECURITY_SYSTEM_PROMPT,
    CodeSecurityReport,
    format_code_security_prompt,
)
from app.review_engine.state import RawFinding, ReviewState

logger = logging.getLogger("pr_sentinel.code_specialist")
settings = get_settings()


async def _analyze_hunk(
    semaphore: asyncio.Semaphore,
    structured_llm: Any,
    llm: Any,
    file_path: str,
    language: str,
    h_ctx: dict[str, Any],
    fallback_structured_llm: Any | None = None,
    fallback_llm: Any | None = None,
) -> list[RawFinding]:
    """Analyze a single diff hunk with bounded concurrency."""
    hunk = h_ctx.get("hunk", {})
    hunk_lines = hunk.get("lines", [])
    hunk_text = "\n".join(
        f"{'+' if line_item.get('type') == 'add' else ('-' if line_item.get('type') == 'delete' else ' ')}{line_item.get('content', '')}"
        for line_item in hunk_lines
    )
    surrounding_code = h_ctx.get("surrounding_code", "")

    user_prompt = format_code_security_prompt(
        file_path=file_path,
        hunk_text=hunk_text,
        surrounding_code=surrounding_code,
        language=language,
    )
    messages = [
        SystemMessage(content=CODE_SECURITY_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ]

    async with semaphore:
        try:
            if structured_llm is not None:
                response: CodeSecurityReport = await LLMFactory.ainvoke_with_retry(
                    structured_llm,
                    messages,
                    fallback_runnable=fallback_structured_llm,
                    operation_name=f"code_specialist({file_path})",
                )
                findings: list[RawFinding] = []
                for finding in response.findings:
                    finding.file_path = file_path
                    findings.append(finding)
                return findings
            elif llm is not None:
                res = await LLMFactory.ainvoke_with_retry(
                    llm,
                    messages,
                    fallback_runnable=fallback_llm,
                    operation_name=f"code_specialist_raw({file_path})",
                )
                logger.debug("Raw LLM response: %s", res.content)
        except Exception as exc:
            logger.error("Error running code_specialist on %s: %s", file_path, exc)

    return []


async def code_specialist_node(state: ReviewState) -> dict[str, Any]:
    """LangGraph node: Analyzes modified code hunks concurrently for OWASP security vulnerabilities."""
    file_contexts = state.get("file_contexts", [])
    raw_findings: list[RawFinding] = list(state.get("raw_findings", []))

    if not file_contexts:
        logger.info("No file contexts to analyze in code_specialist_node.")
        return {"raw_findings": raw_findings}

    try:
        llm = LLMFactory.get_chat_model()
        structured_llm = llm.with_structured_output(CodeSecurityReport)
    except Exception as exc:
        logger.warning("Could not initialize structured LLM for code specialist: %s", exc)
        llm = None
        structured_llm = None

    if llm is None and structured_llm is None:
        logger.warning("Skipping code_specialist_node because LLM client is unavailable.")
        return {"raw_findings": raw_findings}

    hunk_tasks: list[tuple[str, str, dict[str, Any]]] = []
    for f_ctx in file_contexts:
        file_path = f_ctx.get("file_path", "")
        language = f_ctx.get("language", "unknown")
        for h_ctx in f_ctx.get("hunk_contexts", []):
            hunk_tasks.append((file_path, language, h_ctx))

    if not hunk_tasks:
        return {"raw_findings": raw_findings}

    if len(hunk_tasks) > settings.MAX_HUNKS_PER_PR:
        logger.warning(
            "PR has %d hunks, capping code_specialist analysis at MAX_HUNKS_PER_PR=%d.",
            len(hunk_tasks),
            settings.MAX_HUNKS_PER_PR,
        )
        hunk_tasks = hunk_tasks[: settings.MAX_HUNKS_PER_PR]

    fallback_llm = LLMFactory.get_fallback_chat_model()
    fallback_structured_llm = (
        fallback_llm.with_structured_output(CodeSecurityReport) if fallback_llm else None
    )

    semaphore = asyncio.Semaphore(settings.LLM_HUNK_CONCURRENCY)
    results = await asyncio.gather(
        *[
            _analyze_hunk(
                semaphore=semaphore,
                structured_llm=structured_llm,
                llm=llm,
                file_path=file_path,
                language=language,
                h_ctx=h_ctx,
                fallback_structured_llm=fallback_structured_llm,
                fallback_llm=fallback_llm,
            )
            for file_path, language, h_ctx in hunk_tasks
        ]
    )

    for hunk_findings in results:
        raw_findings.extend(hunk_findings)

    logger.info("Code specialist node finished. Total raw findings: %d", len(raw_findings))
    return {"raw_findings": raw_findings}
