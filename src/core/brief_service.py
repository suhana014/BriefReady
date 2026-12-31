
from __future__ import annotations

from typing import Any

from src.core.checklist import get_checklist, get_slot_rule
from src.core.decision_engine import classify_extraction
from src.models.extraction import Extraction
from src.models.response import (
    BriefResponse,
    ClientQuestion,
    ConfirmedRequirement,
    Deliverable,
    MissingDecision,
    OriginalQuote,
    PendingItem,
    Readiness,
    SourceDocument,
    UnclearDetail,
)
from src.services.gemini_client import create_client, generate_structured
from src.utils.config import PROJECT_ROOT, Settings, load_settings

def _question_for_decision(
    slot: str,
    status: str,
    reason: str | None = None,
    project_type: str | None = None,
) -> str:
    """Generate clear, project-specific questions for unresolved decisions."""

    if status == "conflict":
        if slot == "functionality":
            return (
                "Your request asks for email-based registration and login, "
                "but also says users should not create accounts or provide "
                "personal information. Should the website include user "
                "accounts, or should it work without registration and login?"
            )

        return (
            f"Your request contains conflicting instructions about "
            f"{slot.replace('_', ' ')}. Which instruction should we follow? "
            "Please confirm the final requirement."
        )

    questions = {
        "purpose": (
            "What is the main goal of the website, and what should "
            "visitors be able to accomplish?"
        ),

        "pages": (
            "Which pages would you like on the website? For example, "
            "Home, About, Portfolio/Gallery, Services and Contact."
            if project_type == "website"
            else
            "Which pages would you like on the online store? For example, "
            "Home, Product Catalogue, Product Details, Cart, Checkout "
            "and Contact."
        ),

        "functionality": (
            "What specific features should the website include? For example, "
            "contact forms, appointment booking, user accounts, search "
            "or other interactive features."
        ),

        "product_catalogue": (
            "Which products or product categories should be displayed, "
            "and what information should each product include?"
        ),

        "payment_provider": (
            "How should customers pay for their orders? Would you prefer "
            "online payment through a payment gateway, payment on delivery "
            "or collection, or both?"
        ),

        "currency": (
            "Which currency should the website use for displaying prices "
            "and accepting payments?"
        ),

        "design_direction": (
            "Could you share a reference website, colour palette or visual "
            "style that matches your expectations?"
        ),

        "content_and_images": (
            "Will you provide the website text, photographs and other "
            "images, or should these be created or sourced separately?"
        ),

        "mobile_support": (
            "Should the website be responsive across mobile phones, "
            "tablets and desktop computers?"
        ),

        "shipping": (
            "Will the store offer domestic shipping, international "
            "shipping, both, or neither?"
            if status in {"unclear", "conflict"}
            else
            "Will orders be delivered to customers, collected in-store, "
            "or should both options be available?"
        ),

        "hosting_and_domain": (
            "Do you already have a domain and hosting provider, or should "
            "these be arranged for the project?"
        ),

        "budget": (
            "Could you confirm the total project budget and whether it "
            "includes hosting, domain and other third-party costs?"
        ),

        "deadline": (
            "What exact date or timeframe would you like the completed "
            "website delivered by?"
        ),
    }

    if slot == "deadline" and status == "unclear":
        return (
            "What is your preferred delivery date? Could you share an "
            "exact date or a specific timeframe?"
        )

    return questions.get(
        slot,
        f"Could you please clarify your requirements for "
        f"{slot.replace('_', ' ')}?",
    )

def _deliverable_guidance(
    slot: str,
    title: str,
) -> tuple[str, list[str]]:
    """Return actionable task descriptions and completion criteria."""

    guidance = {
        "purpose": (
            "Define the project's objective, intended audience, problem "
            "being solved and expected outcome.",
            [
                "The target audience and main objective are documented.",
                "The expected outcome is clearly described and approved.",
            ],
        ),

        "pages": (
            "Create a sitemap listing every required page, its purpose "
            "and the main content or sections it should contain.",
            [
                "All required pages are listed in the sitemap.",
                "Each page has a documented purpose and key content.",
            ],
        ),

        "functionality": (
            "Translate confirmed features into user actions, workflows "
            "and functional acceptance criteria.",
            [
                "Each confirmed feature has a clear description.",
                "Important user workflows and expected outcomes are documented.",
            ],
        ),

        "product_catalogue": (
            "Define product categories and the information needed for "
            "each product, including names, descriptions, prices and variants "
            "where applicable.",
            [
                "Product categories and required product fields are documented.",
                "The source and ownership of product information are confirmed.",
            ],
        ),

        "payment_provider": (
            "Document the selected payment methods and payment provider, "
            "including any relevant integration requirements.",
            [
                "The accepted payment methods are confirmed.",
                "The payment provider and integration requirements are documented.",
            ],
        ),

        "currency": (
            "Confirm the currency used for product prices, checkout "
            "and payment transactions.",
            [
                "The display and transaction currency are documented.",
                "Price formatting requirements are confirmed.",
            ],
        ),

        "design_direction": (
            "Prepare a design direction covering visual references, "
            "colour palette, typography, layout preferences and other "
            "confirmed design expectations.",
            [
                "The design references and visual preferences are documented.",
                "The proposed design direction is reviewed and approved.",
            ],
        ),

        "content_and_images": (
            "Prepare a content and asset inventory covering required text, "
            "photographs, graphics and who will provide each item.",
            [
                "Required content and visual assets are listed.",
                "Content and asset responsibilities are confirmed.",
            ],
        ),

        "mobile_support": (
            "Document supported device categories, responsive behaviour "
            "and the expected experience across screen sizes.",
            [
                "Supported device categories are confirmed.",
                "Responsive layout expectations are documented.",
            ],
        ),

        "shipping": (
            "Document delivery methods, serviceable locations, shipping "
            "charges and any relevant delivery restrictions.",
            [
                "Available delivery and collection methods are confirmed.",
                "Shipping zones, charges and restrictions are documented.",
            ],
        ),

        "hosting_and_domain": (
            "Confirm domain ownership, hosting arrangements and the "
            "responsibilities for deployment and website maintenance.",
            [
                "Domain and hosting arrangements are documented.",
                "Deployment and access responsibilities are confirmed.",
            ],
        ),

        "budget": (
            "Prepare a project cost breakdown covering development, "
            "hosting, domain and relevant third-party services.",
            [
                "The total approved project budget is documented.",
                "Included costs and separately payable expenses are identified.",
            ],
        ),

        "deadline": (
            "Prepare a delivery timeline with target dates, milestones "
            "and dependencies that could affect completion.",
            [
                "The target delivery date or timeframe is confirmed.",
                "Major milestones and their dependencies are documented.",
            ],
        ),
    }

    return guidance.get(
        slot,
        (
            f"Document the requirements and implementation plan for {title.lower()}.",
            [
                f"The requirements for {title.lower()} are documented.",
                "The relevant details are reviewed and approved.",
            ],
        ),
    )

def analyze_brief(
    client_message: str,
    settings: Settings | None = None,
    client: Any = None,
) -> BriefResponse:
    """Run Gemini extraction, deterministic classification and brief assembly."""

    if not isinstance(client_message, str) or not client_message.strip():
        raise ValueError("Please paste a client brief before analysing it.")

    settings = settings or load_settings()
    gemini = client or create_client(settings)

    prompt_path = PROJECT_ROOT / "prompts" / "module0_smoke_test.txt"
    system_prompt = prompt_path.read_text(encoding="utf-8")

    extraction = generate_structured(
        gemini,
        settings,
        system_instruction=system_prompt,
        user_text=client_message,
        schema=Extraction,
    )

    print("\n========== BRIEFREADY RAW EXTRACTION ==========")
    for item in extraction.items:
        print(
            f"SLOT: {item.slot} | "
            f"VALUE: {item.value} | "
            f"NEGATED: {item.negated} | "
            f"AMBIGUOUS: {item.ambiguous} | "
            f"QUOTE: {item.quote}"
        )
    print("========== END RAW EXTRACTION ==========\n")


    if extraction.project_type == "unsupported":
        raise ValueError(
            "Please provide a brief for a website or an online store."
        )

    source = SourceDocument(
        id="source-client",
        kind="client_message",
        text=client_message,
    )

    decisions = classify_extraction(extraction)

    rules = list(get_checklist(extraction.project_type))

    if (
        extraction.project_type == "website"
        and any(
            item.slot == "payment_provider"
            for item in extraction.items
        )
        and not any(
            rule.slot_id == "payment_provider"
            for rule in rules
        )
    ):
        rules.append(get_slot_rule("payment_provider"))

    quotes: list[OriginalQuote] = []
    item_quote: dict[int, str] = {}
    pending: list[PendingItem] = []

    for i, item in enumerate(extraction.items):
        start = client_message.find(item.quote)

        if start < 0:
            pending.append(
                PendingItem(
                    id=f"pending-quote-{i+1}",
                    slot_id=item.slot,
                    title=item.slot.replace("_", " ").title(),
                    proposed_value=item.value,
                    quote_ids=[],
                    problem=(
                        "Evidence quote did not match the original "
                        "client message exactly."
                    ),
                )
            )
            continue

        existing = next(
            (
                q
                for q in quotes
                if q.start == start
                and q.end == start + len(item.quote)
                and q.text == item.quote
            ),
            None,
        )

        if existing:
            item_quote[i] = existing.id
            continue

        qid = f"quote-{i+1}"
        item_quote[i] = qid

        quotes.append(
            OriginalQuote(
                id=qid,
                source_id=source.id,
                text=item.quote,
                start=start,
                end=start + len(item.quote),
            )
        )

    confirmed: list[ConfirmedRequirement] = []
    unclear: list[UnclearDetail] = []
    missing: list[MissingDecision] = []
    questions: list[ClientQuestion] = []
    open_slots: set[str] = set()
    exclusion_notes: list[str] = []

    for decision in decisions:
        slot = decision.slot_id

        pairs = [
            (item, item_quote[i])
            for i, item in enumerate(extraction.items)
            if item.slot == slot and i in item_quote
        ]

        if decision.status == "confirmed":

            valid_pairs = [
                (item, qid)
                for item, qid in pairs
                if not item.negated and not item.ambiguous
            ]

            if valid_pairs:

                combined_value = "; ".join(
                    dict.fromkeys(
                        item.value.strip()
                        for item, _ in valid_pairs
                        if item.value.strip()
                    )
                )

                quote_ids = list(
                    dict.fromkeys(
                        qid
                        for _, qid in valid_pairs
                    )
                )

                if combined_value and quote_ids:
                    confirmed.append(
                        ConfirmedRequirement(
                            id=f"req-{slot}",
                            slot_id=slot,
                            title=decision.title,
                            value=combined_value,
                            quote_ids=quote_ids,
                        )
                    )

            if decision.items and not valid_pairs:
                open_slots.add(slot)

        elif decision.status == "excluded":

            exclusion_notes.append(
                f"{decision.title}: explicitly excluded by the client."
            )

        elif decision.status in {"unclear", "conflict", "missing"}:

            open_slots.add(slot)
            qid = f"question-{slot}"

            question_text = _question_for_decision(
                slot=slot,
                status=decision.status,
                reason=decision.reason,
                project_type=extraction.project_type,
            )

            if decision.status == "missing":

                missing.append(
                    MissingDecision(
                        id=f"missing-{slot}",
                        slot_id=slot,
                        title=decision.title,
                        criticality=decision.criticality,
                        question_ids=[qid],
                    )
                )

            else:

                reason = (
                    decision.reason
                    or "This requirement needs clarification."
                )

                unclear.append(
                    UnclearDetail(
                        id=f"unclear-{slot}",
                        slot_id=slot,
                        title=decision.title,
                        stated_value=(
    "Client wants: "
    + "; ".join(
        x.value for x, _ in pairs if not x.negated
    )
    + (
        "\nClient rejects: "
        + "; ".join(
            x.value for x, _ in pairs if x.negated
        )
        if any(x.negated for x, _ in pairs)
        else ""
    )
) or None,                        reason=reason,
                        criticality=decision.criticality,
                        quote_ids=list(
                            dict.fromkeys(q for _, q in pairs)
                        ),
                        question_ids=[qid],
                    )
                )

            questions.append(
                ClientQuestion(
                    id=qid,
                    slot_id=slot,
                    text=question_text,
                    rank=len(questions) + 1,
                    unblocks_deliverable_ids=[
                        f"deliverable-{slot}"
                    ],
                    affects_deliverable_ids=[
                        f"deliverable-{slot}"
                    ],
                )
            )

    deliverables: list[Deliverable] = []

    for rule in rules:
        blocked = rule.slot_id in open_slots

        description, definition_of_done = _deliverable_guidance(
            str(rule.slot_id),
            rule.title,
        )

        deliverables.append(
            Deliverable(
                id=f"deliverable-{rule.slot_id}",
                title=rule.title,
                description=description,
                source="template",
                task_state="blocked" if blocked else "start_now",
                blocked_reason="needs_client_answer" if blocked else None,
                waiting_on_slot_ids=(
                    [rule.slot_id] if blocked else []
                ),
                depends_on=[],
                definition_of_done=definition_of_done,
            )
        )

    total = len(rules)

    addressed = {
        d.slot_id
        for d in decisions
        if d.status in {"confirmed", "excluded"}
    }

    coverage = round(100 * len(addressed) / total) if total else 0

    critical_open = any(
        d.slot_id in open_slots
        and d.criticality in {"gate", "blocker"}
        for d in decisions
    )

    readiness = (
        Readiness.NEEDS_REVIEW if pending
        else Readiness.BLOCKED if critical_open
        else Readiness.PARTLY_READY if open_slots
        else Readiness.READY
    )

    notes = [
        "AI extraction is a proposal. Review every requirement and client question before sharing."
    ] + exclusion_notes

    if pending:
        notes.append(
            "One or more evidence quotes need manual review."
        )

    return BriefResponse(
        schema_version="1.0",
        project_type=extraction.project_type,
        readiness=readiness,
        is_provisional=True,
        coverage_percent=coverage,
        review_notes=notes,
        sources=[source],
        confirmed_requirements=confirmed,
        unclear_details=unclear,
        missing_decisions=missing,
        original_quotes=quotes,
        deliverables=deliverables,
        client_questions=questions,
        pending_review=pending,
    )

def apply_review(
    brief: BriefResponse,
    decisions: dict[str, Any],
) -> BriefResponse:
    """Apply freelancer edits to confirmed requirement values."""

    if not isinstance(brief, BriefResponse):
        brief = BriefResponse.model_validate(brief)

    known = {
        item.id for item in brief.confirmed_requirements
    }

    unknown = sorted(set(decisions) - known)

    if unknown:
        raise ValueError(
            f"Unknown/non-editable review IDs: {', '.join(unknown)}"
        )

    revised = []

    for item in brief.confirmed_requirements:
        choice = decisions.get(item.id)

        if choice is None:
            revised.append(item)
            continue

        if isinstance(choice, str):
            value = choice.strip()

        elif isinstance(choice, dict):
            action = choice.get("action", "edit")

            if action == "accept":
                revised.append(item)
                continue

            if action != "edit":
                raise ValueError(
                    f"Unsupported action for {item.id}: {action}"
                )

            value = str(choice.get("value", "")).strip()

        else:
            raise ValueError(
                f"Invalid decision for {item.id}"
            )

        if not value:
            raise ValueError(
                f"Edited value for {item.id} cannot be empty."
            )

        revised.append(
            item.model_copy(update={"value": value})
        )

    result = brief.model_copy(
        update={
            "confirmed_requirements": revised,
            "review_notes": [
                *brief.review_notes,
                "Freelancer review edits applied; verify wording before sharing.",
            ],
        }
    )

    return BriefResponse.model_validate(result.model_dump())