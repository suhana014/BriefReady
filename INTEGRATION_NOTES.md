# BriefReady — Frontend Integration Notes

## 1. Current Frontend Components

| Frontend component | Current implementation |
|---|---|
| Client request input | Streamlit text area |
| Generate Brief | Button with session state |
| Confirmed requirements | Sample data |
| Unclear details | Sample data |
| Missing decisions | Sample data |
| Original evidence | Sample data |
| Deliverables | Sample data with checkboxes |
| Client questions | Sample data |
| Editable brief | Streamlit text area |
| Final preview | Streamlit code block |

## 2. Planned Backend Integration

Backend interface:

`analyze_brief(client_message, *, settings=None, client=None) -> BriefResponse`

`apply_review(brief, decisions) -> BriefResponse`

The final Pydantic models and exact field types must be confirmed before implementation.

## 3. Expected Response Mapping

| Backend field | Frontend purpose |
|---|---|
| schema_version | Contract compatibility |
| template_version | Brief template identification |
| revision | Current brief revision |
| project_type_confirmed | Project classification |
| confirmed_requirements | Confirmed requirement display |
| pending_items | Pending decision display |
| unclear_details | Ambiguity display |
| invalid_items | Invalid requirement display |
| unmatched_text | Unmatched client statements |
| excluded_slots | Excluded requirement slots |
| original_evidence_quotes | Evidence traceability |
| readiness_status | Overall readiness indicator |
| coverage_score | Requirement coverage |
| deliverables/tasks | Task and deliverable display |
| client_questions | Clarification questions |
| review_log | Human review history |

## 4. Human Review Actions

Planned actions:

- accept
- reject
- answer
- exclude_slot
- include_slot
- acknowledge_unmatched
- dismiss_invalid
- add_task
- set_task_done

The frontend must send review decisions to `apply_review()` and refresh the displayed brief using its returned response.

## 5. Readiness Statuses

- READY
- PARTLY_READY
- BLOCKED
- NEEDS_REVIEW

## 6. Task States

- start_now
- blocked
- done

## 7. Integration Requirements

Before connecting the backend, confirm:

- Exact Pydantic field names and types.
- Required versus optional fields.
- Nested object structures and identifiers.
- Review decision input format.
- Error and validation response format.
- Whether backend functions are synchronous or asynchronous.
- How the backend module will be imported.

## 8. Integration Principle

AI Understands. Rule Engine Validates. Freelancer Decides.

The frontend must display backend-derived results and must not independently invent readiness scores or requirement classifications.

## 9. Current Status

Frontend prototype: implemented and deployed.

Backend Contract 1.1: awaiting final implementation and audit.

Integration: pending exact backend contract.