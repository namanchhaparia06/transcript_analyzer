"""
Streamlit App for Call Transcript Analyzer
Deploy to Streamlit Cloud
"""

import streamlit as st
import json
from call_analyzer import CallTranscriptAnalyzer
import os

# Page configuration
st.set_page_config(
    page_title="Call Transcript Analyzer",
    page_icon="📞",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    .stTextArea textarea {
        font-family: 'Courier New', monospace;
    }
    .success-box {
        padding: 20px;
        border-radius: 10px;
        background-color: #d4edda;
        border: 2px solid #28a745;
        color: #155724;
    }
    .error-box {
        padding: 20px;
        border-radius: 10px;
        background-color: #f8d7da;
        border: 2px solid #dc3545;
        color: #721c24;
    }
    .metric-card {
        background: white;
        padding: 15px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'analyzer' not in st.session_state:
    api_key = os.getenv("GROQ_API_KEY", "")
    if api_key:
        st.session_state.analyzer = CallTranscriptAnalyzer(api_key)
    else:
        st.session_state.analyzer = None

if 'results' not in st.session_state:
    st.session_state.results = None

# Header
st.title("📞 Call Transcript Analyzer")
st.markdown("**AI-Powered Analysis for Debt Collection Calls**")
st.markdown("---")

# GitHub link
st.markdown("""
<div style='text-align: center; padding: 10px;'>
    <a href='https://github.com/yourusername/call-transcript-analyzer' target='_blank'>
        🔗 View on GitHub
    </a>
</div>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.header("⚙️ Configuration")

    # API Key input
    api_key_input = st.text_input(
        "Groq API Key",
        type="password",
        value=os.getenv("GROQ_API_KEY", ""),
        help="Enter your Groq API key"
    )

    if api_key_input and not st.session_state.analyzer:
        st.session_state.analyzer = CallTranscriptAnalyzer(api_key_input)
        st.success("✓ API Key configured")

    st.markdown("---")

    st.header("📋 Sample Transcript")
    if st.button("Load Sample", use_container_width=True):
        sample = [
            {"role": "Assistant", "stime": 0, "utterance": "Thank you for calling Recovery Services Inc. I'm Daniel, a virtual agent. How can I assist you?", "etime": 8},
            {"role": "User", "stime": 8, "utterance": "I want to pay off my account.", "etime": 11},
            {"role": "Assistant", "stime": 11, "utterance": "I can help you with that. May I have your phone number?", "etime": 15},
            {"role": "User", "stime": 15, "utterance": "Nine seven three eight eight eight one two three four.", "etime": 21},
            {"role": "Assistant", "stime": 21, "utterance": "Thank you. Confirming nine seven three eight eight eight one two three four?", "etime": 27},
            {"role": "User", "stime": 27, "utterance": "Yes.", "etime": 28},
            {"role": "Assistant", "stime": 28, "utterance": "And your full name?", "etime": 30},
            {"role": "User", "stime": 30, "utterance": "James Anderson.", "etime": 33},
            {"role": "Assistant", "stime": 33, "utterance": "Your date of birth?", "etime": 35},
            {"role": "User", "stime": 35, "utterance": "December twenty fifth nineteen seventy seven.", "etime": 41},
            {"role": "Assistant", "stime": 41, "utterance": "Thank you, James. This is an attempt to collect a debt. Your current balance is eight hundred forty three dollars and fifty cents. Can you pay this today?", "etime": 52},
            {"role": "User", "stime": 52, "utterance": "Yes, I have my card ready. What's this debt for, though?", "etime": 57},
            {"role": "Assistant", "stime": 57, "utterance": "This is from a personal loan account with QuickCash Lending that defaulted in February of twenty twenty five. Does that sound familiar?", "etime": 67},
            {"role": "User", "stime": 67, "utterance": "Oh yeah, the payday loan. I forgot about that.", "etime": 71},
            {"role": "Assistant", "stime": 71, "utterance": "Yes, it's been several months now, and interest has accrued, which is why the balance is higher than the original loan amount.", "etime": 80},
            {"role": "User", "stime": 80, "utterance": "How much was the original loan?", "etime": 83},
            {"role": "Assistant", "stime": 83, "utterance": "The original loan was five hundred dollars. With interest and fees, it's now eight hundred forty three dollars and fifty cents.", "etime": 91},
            {"role": "User", "stime": 91, "utterance": "Wow, that's almost double. Can you waive some of those fees?", "etime": 96},
            {"role": "Assistant", "stime": 96, "utterance": "For immediate payment today, I can reduce the balance to seven hundred fifty dollars even. Would that work for you?", "etime": 110},
            {"role": "User", "stime": 110, "utterance": "I guess that's better than nothing.", "etime": 114},
            {"role": "Assistant", "stime": 114, "utterance": "Would you like to proceed with the payment of seven hundred fifty dollars?", "etime": 121},
            {"role": "User", "stime": 121, "utterance": "Yeah, let's do it.", "etime": 123},
            {"role": "Assistant", "stime": 123, "utterance": "Great. We accept Visa and Mastercard. What's your card number?", "etime": 128},
            {"role": "User", "stime": 128, "utterance": "Four nine two seven six five four three two one zero.", "etime": 136},
            {"role": "Assistant", "stime": 148, "utterance": "I'm sorry, that appears to be only eleven digits. Credit card numbers must be between twelve and sixteen digits.", "etime": 159}
        ]
        st.session_state.sample_transcript = json.dumps(sample, indent=2)
        st.success("Sample loaded! Paste in main area.")

    st.markdown("---")

    st.header("ℹ️ About")
    st.markdown("""
    This application analyzes debt collection call transcripts using Groq AI (Llama 3.3 70B).

    **Features:**
    - Extract payment attempts & intent
    - Analyze customer sentiment
    - Evaluate agent performance
    - Validate payment information (correct endpoint: `/api/validate-payment`)
    - Handles multiple payment attempts

    **Student ID:** 70122200018
    **Model:** Llama 3.3 70B Versatile
    """)

# Main content
col1, col2 = st.columns([1, 1])

with col1:
    st.header("📝 Input")

    # 1) File upload first (bind transcript_id to filename)
    uploaded_file = st.file_uploader(
        "Upload a JSON file (recommended)",
        type=['json'],
        help="When a file is uploaded, the transcript ID is set to the filename automatically."
    )

    # 2) Transcript ID (auto-fills & locks if file uploaded)
    default_tid = uploaded_file.name if uploaded_file else "transcript_001.json"
    transcript_id = st.text_input(
        "Transcript ID",
        value=default_tid,
        disabled=bool(uploaded_file),
        help="When a file is uploaded, this equals the filename automatically."
    )

    # 3) Transcript JSON text area
    transcript_json = st.text_area(
        "Transcript JSON",
        height=420,
        placeholder='Paste your transcript JSON here...\n\nExample:\n[\n  {\n    "role": "Assistant",\n    "stime": 0,\n    "utterance": "Hello...",\n    "etime": 5\n  }\n]',
        value=st.session_state.get('sample_transcript', '')
    )

    # If a file is uploaded, override the text area
    if uploaded_file:
        transcript_json = uploaded_file.read().decode('utf-8')
        st.success(f"✓ Loaded {uploaded_file.name}")
        st.caption(f"Using transcript ID from file: **{uploaded_file.name}**")

    # Analyze button
    if st.button("🚀 Analyze Transcript", type="primary", use_container_width=True):
        if not st.session_state.analyzer:
            st.error("❌ Please provide a Groq API key in the sidebar")
        elif not transcript_json.strip():
            st.error("❌ Please provide a transcript to analyze")
        elif not transcript_id.strip():
            st.error("❌ Please provide a transcript ID")
        else:
            try:
                with st.spinner("🔄 Analyzing transcript..."):
                    transcript = json.loads(transcript_json)

                    results = st.session_state.analyzer.analyze_call_transcript(
                        transcript,
                        transcript_id  # filename when uploaded
                    )

                    st.session_state.results = results
                    st.success("✓ Analysis complete!")

            except json.JSONDecodeError as e:
                st.error(f"❌ Invalid JSON: {e}")
            except Exception as e:
                st.error(f"❌ Error: {e}")

with col2:
    st.header("📊 Results")

    if st.session_state.results:
        results = st.session_state.results

        tab1, tab2, tab3 = st.tabs(["📋 Call Analysis", "💳 Payment Attempts", "🔍 API Validation"])

        with tab1:
            st.subheader("Task 1: Call Analysis")
            task1 = results.get('task1_analysis', {})

            col_a, col_b = st.columns(2)
            with col_a:
                st.metric(
                    "Payment Attempted",
                    "✓ Yes" if task1.get('payment_attempted', False) else "✗ No",
                )
            with col_b:
                st.metric(
                    "Customer Intent",
                    "✓ Genuine" if task1.get('customer_intent', False) else "✗ Not Genuine",
                )

            st.markdown("**Customer Sentiment**")
            sentiment = task1.get('customer_sentiment', {})
            classification = sentiment.get('classification', 'Unknown')
            color_map = {'Satisfied': '🟢','Neutral': '🔵','Frustrated': '🟡','Hostile': '🔴'}
            st.markdown(f"### {color_map.get(classification, '⚪')} {classification}")
            st.info(sentiment.get('description', 'No description available'))

            st.markdown("**Agent Performance**")
            st.write(task1.get('agent_performance', 'No assessment available'))

            st.markdown("**📅 Timeline Events**")
            for event in task1.get('timestamped_events', []):
                event_type = event.get('event_type', 'unknown')
                timestamp = event.get('timestamp', '00:00')
                description = event.get('description', '')
                type_emoji = {
                    'disclosure': '📢',
                    'offer_negotiation': '💰',
                    'payment_setup_attempt': '💳',
                    'customer_frustration': '😤'
                }
                emoji = type_emoji.get(event_type, '📌')
                with st.expander(f"{emoji} {timestamp} - {event_type.replace('_',' ').title()}"):
                    st.write(description)

        with tab2:
            st.subheader("Task 2: Extracted Payment Attempts")

            t2 = results.get('task2_payment', {})
            attempts = t2.get('extraction', []) or []

            if not attempts:
                st.info("No payment attempts extracted.")
            else:
                for i, attempt in enumerate(attempts, start=1):
                    with st.container(border=True):
                        st.markdown(f"**Attempt #{i}**")
                        col_p1, col_p2 = st.columns(2)
                        with col_p1:
                            st.markdown("**Card Number**")
                            st.code(attempt.get('card_number') or attempt.get('cardNumber') or 'N/A')

                            st.markdown("**Expiry Date**")
                            st.code(attempt.get('expiry_date') or attempt.get('expiry') or 'N/A')

                            st.markdown("**CVV**")
                            st.code(attempt.get('cvv', 'N/A'))
                        with col_p2:
                            st.markdown("**Cardholder Name**")
                            st.code(attempt.get('cardholder_name') or attempt.get('cardholderName') or 'N/A')

                            st.markdown("**Amount**")
                            amount = attempt.get('amount')
                            st.code(amount if amount is not None else 'N/A')

                            st.markdown("**Validity (LLM)**")
                            is_valid = attempt.get('is_valid', False)
                            if is_valid:
                                st.success("✓ VALID")
                            else:
                                st.error("✗ INVALID")

                            if not is_valid:
                                st.warning(f"**Failure Reason (LLM):** {attempt.get('failure_reason','Unknown')}")

        with tab3:
            st.subheader("API Validation Results (per attempt)")

            t2 = results.get('task2_payment', {})
            api_results = t2.get('api_results', []) or []

            if not api_results:
                st.info("No API results available.")
            else:
                for row in api_results:
                    idx = row.get("attempt_index", "?")
                    api_resp = row.get("api_response", {})
                    success = api_resp.get("success", False)

                    with st.container(border=True):
                        st.markdown(f"### Attempt #{idx}")
                        if success:
                            st.markdown("""
                            <div class='success-box'>
                                <h3>✅ CORRECT</h3>
                                <p>Extraction and validity matched the ground truth.</p>
                            </div>
                            """, unsafe_allow_html=True)
                        else:
                            st.markdown("""
                            <div class='error-box'>
                                <h3>❌ INCORRECT</h3>
                                <p>Mismatch with ground truth. Check fields or failure_reason.</p>
                            </div>
                            """, unsafe_allow_html=True)

                        with st.expander("Request Payload Sent"):
                            st.json(row.get("request_payload", {}))
                        with st.expander("Raw API Response"):
                            st.json(api_resp)

        # Download results
        out_tid = results.get('transcript_id', 'results')
        st.download_button(
            label="📥 Download Results (JSON)",
            data=json.dumps(results, indent=2),
            file_name=f"{out_tid}_results.json",
            mime="application/json"
        )

    else:
        st.info("👈 Upload and analyze a transcript to see results here")

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>Built with Groq AI (Llama 3.3 70B) • Streamlit • Python</p>
    <p>Student ID: 70122200018</p>
</div>
""", unsafe_allow_html=True)
