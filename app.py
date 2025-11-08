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
            {"role": "User", "stime": 52, "utterance": "Yes, I have my card ready.", "etime": 57},
            {"role": "Assistant", "stime": 57, "utterance": "Great. We accept Visa and Mastercard. What's your card number?", "etime": 63},
            {"role": "User", "stime": 63, "utterance": "Four nine two seven six five four three two one zero.", "etime": 70},
            {"role": "Assistant", "stime": 70, "utterance": "I'm sorry, that appears to be only eleven digits. Credit card numbers must be between twelve and sixteen digits.", "etime": 80}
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
    - Validate payment information
    - API integration testing
    
    **SAP ID:** 70122200018
    **Model:** Llama 3.3 70B Versatile
    """)

# Main content
col1, col2 = st.columns([1, 1])

with col1:
    st.header("📝 Input")

    # 1) File upload first (so we can bind transcript_id to filename)
    uploaded_file = st.file_uploader(
        "Upload a JSON file (recommended)",
        type=['json'],
        help="Upload a transcript JSON file. If provided, the transcript ID will be set to the filename automatically."
    )

    # 2) Transcript ID input (auto-fills and locks when a file is uploaded)
    default_tid = uploaded_file.name if uploaded_file else "transcript_001"
    transcript_id = st.text_input(
        "Transcript ID",
        value=default_tid,
        disabled=bool(uploaded_file),
        help="When a file is uploaded, this is set to the filename automatically"
    )

    # 3) Transcript JSON input (paste or will be replaced by uploaded file)
    transcript_json = st.text_area(
        "Transcript JSON",
        height=400,
        placeholder='Paste your transcript JSON here...\n\nExample:\n[\n  {\n    "role": "Assistant",\n    "stime": 0,\n    "utterance": "Hello...",\n    "etime": 5\n  }\n]',
        value=st.session_state.get('sample_transcript', '')
    )

    # If a file is uploaded, override text area content and show notice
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
                    # Parse transcript
                    transcript = json.loads(transcript_json)

                    # Always pass the value shown in the Transcript ID box.
                    # When a file is uploaded, it's the filename; otherwise it's the manual input.
                    tid_for_llm = transcript_id

                    # Analyze
                    results = st.session_state.analyzer.analyze_call_transcript(
                        transcript,
                        tid_for_llm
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
        
        # Tabs for different result sections
        tab1, tab2, tab3 = st.tabs(["📋 Call Analysis", "💳 Payment Info", "🔍 API Validation"])
        
        with tab1:
            st.subheader("Task 1: Call Analysis")
            
            if 'task1_analysis' in results:
                task1 = results['task1_analysis']
                
                # Metrics row
                col_a, col_b = st.columns(2)
                with col_a:
                    payment_attempted = task1.get('payment_attempted', False)
                    st.metric(
                        "Payment Attempted",
                        "✓ Yes" if payment_attempted else "✗ No",
                        delta=None
                    )
                
                with col_b:
                    customer_intent = task1.get('customer_intent', False)
                    st.metric(
                        "Customer Intent",
                        "✓ Genuine" if customer_intent else "✗ Not Genuine",
                        delta=None
                    )
                
                # Sentiment
                st.markdown("**Customer Sentiment**")
                sentiment = task1.get('customer_sentiment', {})
                classification = sentiment.get('classification', 'Unknown')
                
                # Color code sentiment
                color_map = {
                    'Satisfied': '🟢',
                    'Neutral': '🔵',
                    'Frustrated': '🟡',
                    'Hostile': '🔴'
                }
                
                st.markdown(f"### {color_map.get(classification, '⚪')} {classification}")
                st.info(sentiment.get('description', 'No description available'))
                
                # Agent Performance
                st.markdown("**Agent Performance**")
                st.write(task1.get('agent_performance', 'No assessment available'))
                
                # Timeline Events
                st.markdown("**📅 Timeline Events**")
                events = task1.get('timestamped_events', [])
                
                for event in events:
                    event_type = event.get('event_type', 'unknown')
                    timestamp = event.get('timestamp', '00:00')
                    description = event.get('description', '')
                    
                    # Event type emoji
                    type_emoji = {
                        'disclosure': '📢',
                        'offer_negotiation': '💰',
                        'payment_setup_attempt': '💳',
                        'customer_frustration': '😤'
                    }
                    
                    emoji = type_emoji.get(event_type, '📌')
                    
                    with st.expander(f"{emoji} {timestamp} - {event_type.replace('_', ' ').title()}"):
                        st.write(description)
        
        with tab2:
            st.subheader("Task 2: Payment Extraction")
            
            if 'task2_payment' in results:
                task2 = results['task2_payment']
                extraction = task2.get('extraction', {})
                
                if extraction:
                    # Payment details
                    col_p1, col_p2 = st.columns(2)
                    
                    with col_p1:
                        st.markdown("**Card Number**")
                        st.code(extraction.get('card_number', 'N/A'))
                        
                        st.markdown("**Expiry Date**")
                        st.code(extraction.get('expiry_date', 'N/A'))
                        
                        st.markdown("**CVV**")
                        st.code(extraction.get('cvv', 'N/A'))
                    
                    with col_p2:
                        st.markdown("**Cardholder Name**")
                        st.code(extraction.get('cardholder_name', 'N/A'))
                        
                        st.markdown("**Amount**")
                        amount = extraction.get('amount', 0)
                        st.code(f"${amount:.2f}" if amount else 'N/A')
                        
                        st.markdown("**Validity**")
                        is_valid = extraction.get('is_valid', False)
                        if is_valid:
                            st.success("✓ VALID")
                        else:
                            st.error("✗ INVALID")
                    
                    # Failure reason if invalid
                    if not is_valid:
                        failure_reason = extraction.get('failure_reason', 'Unknown')
                        st.warning(f"**Failure Reason:** {failure_reason}")
                else:
                    st.info("No payment information extracted from transcript")
        
        with tab3:
            st.subheader("API Validation Result")
            
            if 'task2_payment' in results:
                task2 = results['task2_payment']
                api_response = task2.get('api_response', {})
                
                success = api_response.get('success', False)
                
                if success:
                    st.markdown("""
                    <div class='success-box'>
                        <h2>✅ CORRECT</h2>
                        <p>Extraction and validation were accurate!</p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.markdown("""
                    <div class='error-box'>
                        <h2>❌ INCORRECT</h2>
                        <p>Check extraction or validity determination</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                # Show full API response
                with st.expander("View Full API Response"):
                    st.json(api_response)
        
        # Download results (use the transcript_id from results if present)
        out_tid = results.get('transcript_id', transcript_id)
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
    <p>SAP ID: 70122200018</p>
</div>
""", unsafe_allow_html=True)
