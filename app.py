"""
Prior Authorization Decision-Support Assistant
------------------------------------------------
A portfolio demo showing how Claude can support a UM (Utilization Management)
prior-authorization workflow: given a clinical request and a payer's medical
policy/criteria, the assistant extracts the key facts, checks them against the
criteria, and returns a structured recommendation with a clear rationale and
any missing documentation the reviewer would need to ask for.

This is a decision-SUPPORT tool, not an auto-adjudication engine. It always
surfaces its reasoning and flags gaps so a human reviewer makes the final call.
"""

import streamlit as st
from anthropic import Anthropic

st.set_page_config(page_title="Prior Auth Decision-Support Demo", page_icon="🩺", layout="wide")

# --- Client setup -----------------------------------------------------------
# API key is read from Streamlit secrets (set in Streamlit Cloud dashboard),
# never hard-coded and never shown in the UI.
client = Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])

MODEL = "claude-sonnet-4-6"  # keep in sync with latest available model string

SYSTEM_PROMPT = """You are a clinical utilization management (UM) assistant supporting
a prior authorization reviewer. You are given (1) a payer's medical policy / clinical
criteria for a requested service, and (2) the clinical request submitted for that service.

Your job:
1. Extract the key clinical facts from the request (diagnosis, requested procedure/service,
   relevant history, labs, prior treatments tried).
2. Compare those facts against EACH numbered criterion in the policy.
3. For each criterion, state whether it is Met / Not Met / Cannot Determine (insufficient
   documentation), with a one-line reason citing the specific fact that supports your call.
4. Give an overall recommendation: "Meets Criteria - Recommend Approval",
   "Does Not Meet Criteria - Recommend Denial", or "Pend - Additional Information Required".
5. If pending, list EXACTLY what documentation is missing, in reviewer-ready language.

Be conservative: if information is ambiguous or absent, mark it "Cannot Determine" rather
than assuming it favors approval or denial. This tool supports human reviewers; it does not
replace clinical judgment or issue final coverage determinations.

Format your response with clear headers: Extracted Clinical Facts, Criteria Assessment,
Overall Recommendation, Missing Information (if any)."""

EXAMPLE_POLICY = """MEDICAL POLICY: Lumbar Spinal Fusion (Elective, Degenerative Disc Disease)
Criteria - ALL must be met for approval:
1. Diagnosis of degenerative disc disease confirmed by MRI or CT within the last 12 months.
2. Documented failure of at least 6 consecutive weeks of conservative therapy (physical
   therapy, NSAIDs, or epidural steroid injection).
3. Functional impairment documented (e.g., Oswestry Disability Index >= 40%, or physician
   note describing significant limitation in activities of daily living).
4. No red-flag conditions present (cauda equina syndrome, progressive neurological deficit,
   active infection, tumor) that would require urgent/emergent surgery instead.
5. Psychosocial screening completed with no unaddressed contraindications (e.g., untreated
   major depression, active substance use disorder) that would impair post-surgical recovery."""

EXAMPLE_REQUEST = """PRIOR AUTH REQUEST
Patient: 54-year-old male
Requested Service: L4-L5 posterior lumbar interbody fusion
Diagnosis: Degenerative disc disease, L4-L5, confirmed via MRI dated 3 months ago showing
disc height loss and moderate central canal stenosis.
History: Chronic lower back pain x 18 months, radiating to left leg. Completed 8 weeks of
physical therapy with minimal improvement. Trial of NSAIDs (naproxen) ongoing without relief.
No epidural steroid injection attempted.
Functional status: Physician notes patient unable to stand more than 15 minutes, missed
20+ days of work in the last 6 months due to pain.
Neuro exam: No motor deficit, no bowel/bladder dysfunction, no signs of cauda equina.
Psychosocial: No screening documented in submitted records."""

# --- UI -----------------------------------------------------------------
st.title("🩺 Prior Authorization Decision-Support Assistant")
st.caption(
    "Demo: AI-assisted review of a prior-auth request against payer medical policy criteria. "
    "Built as a UM/prior-auth workflow accelerator — supports the reviewer, doesn't replace them."
)

with st.expander("ℹ️ About this demo", expanded=False):
    st.markdown(
        """
        This demonstrates how a large language model can accelerate the **first-pass review**
        step of prior authorization: extracting clinical facts, checking them line-by-line
        against payer criteria, and flagging exactly what's missing — the same triage a UM
        nurse or reviewer does manually today, in seconds instead of minutes.

        **Not a production adjudication system.** No PHI should be entered here; use the
        sample data or de-identified/synthetic scenarios only.
        """
    )

col1, col2 = st.columns(2)

with col1:
    st.subheader("1. Payer Medical Policy / Criteria")
    policy_text = st.text_area(
        "Paste the policy criteria for the requested service",
        value=EXAMPLE_POLICY,
        height=280,
    )

with col2:
    st.subheader("2. Clinical Request")
    request_text = st.text_area(
        "Paste the prior-auth request / clinical summary",
        value=EXAMPLE_REQUEST,
        height=280,
    )

run = st.button("🔍 Review Request Against Criteria", type="primary", use_container_width=True)

if run:
    if not policy_text.strip() or not request_text.strip():
        st.warning("Please provide both the policy criteria and the clinical request.")
    else:
        with st.spinner("Reviewing request against criteria..."):
            user_message = f"""PAYER MEDICAL POLICY / CRITERIA:
{policy_text}

CLINICAL REQUEST TO REVIEW:
{request_text}"""

            response = client.messages.create(
                model=MODEL,
                max_tokens=1500,
                system=SYSTEM_PROMPT,
                messages=[{"role": "user", "content": user_message}],
            )
            result_text = "".join(
                block.text for block in response.content if block.type == "text"
            )

        st.subheader("📋 Review Result")
        st.markdown(result_text)

        st.divider()
        st.caption(
            "⚠️ This output is generated by an AI model for demonstration purposes. "
            "All prior authorization decisions must be made or confirmed by a qualified "
            "clinical reviewer per applicable regulatory and payer requirements."
        )

st.divider()
st.caption("Built by Arvind Zalaki · Prior Auth / UM AI workflow demo · Powered by Claude")
