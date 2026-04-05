import streamlit as st
from grammar_parser import parse_grammar
from cnf_converter import convert_to_cnf
from gnf_converter import convert_to_gnf
from example_grammars import DEFAULT_GRAMMAR, EXAMPLE_GRAMMARS
from utils import download_grammar_text, grammar_to_markdown, render_copy_button

st.set_page_config(
    page_title="CFG to CNF/GNF Visualizer",
    layout="wide",
    initial_sidebar_state="expanded",
)

PAGE_STYLE = """
<style>
body, .stApp {
    background: #f2f4f7;
    color: #000000;
    font-family: Inter, sans-serif;
}
.stMarkdown, .stText, .stWrite, p, label, .stTextArea>div>div>textarea, .stTextInput>div>div>input, .stSelectbox>div>div, .stRadio>div>div {
    color: #000000 !important;
}
.stButton>button, .stDownloadButton>button {
    border-radius: 999px !important;
    padding: 0.8rem 1.2rem;
    font-weight: 600;
    border: none;
    background: #2563eb;
    color: #ffffff;
}
.stButton>button:hover, .stDownloadButton>button:hover {
    opacity: 0.95;
}
.stTextArea>div>div>textarea,
.stTextInput>div>div>input,
.stSelectbox>div>div,
.stRadio>div>div {
    border-radius: 18px;
    background: #f8fafc;
    color: #111827;
}
.stTextArea>div>div>textarea {
    min-height: 280px;
}
.section-card {
    border-radius: 20px;
    padding: 24px;
    background: #ffffff;
    box-shadow: 0 20px 45px rgba(15, 23, 42, 0.08);
    margin-bottom: 22px;
}
.section-card h2, .section-card h3, .section-card p, .section-card label {
    color: #111827;
}
.sidebar .stSelectbox>div>div,
.sidebar .stTextArea>div>div,
.sidebar .stButton>button {
    border-radius: 16px;
}
.stMarkdown, .streamlit-expanderHeader {
    color: #111827;
}
.timeline-box {
    border-radius: 20px;
    border: 1px solid rgba(15, 23, 42, 0.08);
    padding: 16px;
    background: #f9fafb;
}
.timeline-item {
    border-radius: 14px;
    padding: 10px 14px;
    margin-bottom: 10px;
    border: 1px solid rgba(15, 23, 42, 0.1);
    transition: all 0.15s ease;
}
.timeline-item:hover {
    transform: translateX(2px);
    border-color: rgba(37, 99, 235, 0.35);
}
.timeline-item-selected {
    background: rgba(37, 99, 235, 0.1);
    border-color: #2563eb;
}
.action-pill {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.55rem 0.9rem;
    border-radius: 999px;
    background: #eef2ff;
    color: #1d4ed8;
    font-weight: 600;
}
.deploy-link {
    display: inline-block;
    margin-top: 12px;
    padding: 0.85rem 1.15rem;
    border-radius: 999px;
    background: #111827;
    color: #ffffff;
    text-decoration: none;
    font-weight: 700;
}
.deploy-link:hover {
    background: #1f2937;
}
</style>
"""


def show_step_diff(diff):
    if not diff:
        st.info("No structural changes were detected in this transformation stage.")
        return

    html_lines = []
    for lhs, production, state in diff:
        symbol = "✔" if state == "unchanged" else "➕" if state == "added" else "➖"
        css_class = "highlight-unchanged"
        if state == "added":
            css_class = "highlight-added"
        elif state == "removed":
            css_class = "highlight-removed"
        html_lines.append(
            f"<div class='{css_class}' style='margin-bottom:6px; font-family:monospace;'>"
            f"{symbol} <strong>{lhs}</strong> → {' '.join(production)}</div>"
        )
    st.markdown("".join(html_lines), unsafe_allow_html=True)


def render_grammar_panel(grammar, title, description):
    st.markdown(f"### {title}")
    st.write(description)
    st.markdown(grammar_to_markdown(grammar), unsafe_allow_html=True)


def load_example(example_name: str) -> str:
    return EXAMPLE_GRAMMARS.get(example_name, DEFAULT_GRAMMAR)


def main() -> None:
    st.markdown(PAGE_STYLE, unsafe_allow_html=True)
    st.markdown("# CFG to CNF / GNF Visualizer")
    st.markdown(
        "A hands-on learning tool for converting context-free grammars into CNF and GNF with step-by-step clarity."
    )

    if "grammar_input" not in st.session_state:
        st.session_state["grammar_input"] = DEFAULT_GRAMMAR
    if "ui_feedback" not in st.session_state:
        st.session_state["ui_feedback"] = ""

    with st.sidebar:
        st.header("Controls")
        selected_example = st.selectbox("Example grammar", list(EXAMPLE_GRAMMARS.keys()))
        if st.button("Load example", key="load_example"):
            st.session_state["grammar_input"] = load_example(selected_example)
            st.session_state["ui_feedback"] = f"Loaded example: {selected_example}"
        if st.button("Reset input", key="reset_input"):
            st.session_state["grammar_input"] = DEFAULT_GRAMMAR
            st.session_state["ui_feedback"] = "Input reset to default grammar."
        if st.button("Validate grammar", key="validate_grammar"):
            grammar, errors, _ = parse_grammar(st.session_state["grammar_input"])
            if errors:
                st.session_state["ui_feedback"] = "Grammar validation found issues."
            else:
                st.session_state["ui_feedback"] = "Grammar syntax is valid and ready for conversion."
        st.markdown("---")
        st.markdown("**Quick checks**")
        st.write("Use the buttons above to verify grammar input and reset or load examples.")
        st.markdown("---")
        st.markdown("**Run instructions**")
        st.code("pip install streamlit\nstreamlit run app.py")
        st.markdown(
            "<a target='_blank' class='deploy-link' href='https://streamlit.io/cloud'>Deploy on Streamlit</a>",
            unsafe_allow_html=True,
        )

    if st.session_state["ui_feedback"]:
        st.sidebar.success(st.session_state["ui_feedback"])

    left_column, right_column = st.columns([1, 1.4])
    with left_column:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.subheader("Grammar input")
        grammar_input = st.text_area(
            "Enter a CFG rule per line",
            value=st.session_state["grammar_input"],
            height=320,
            key="grammar_input",
            help="Write rules like S -> AB | b and A -> aA | ε. Use uppercase nonterminals and lowercase terminals.",
        )
        st.markdown(
            "<p style='margin-top:12px; color:#475569;'>Example: <code>S -> AB | b</code>, <code>A -> aA | ε</code>, <code>B -> b</code></p>",
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.subheader("Export & interaction")
        st.markdown(
            "Click the copy button below to copy the current grammar to your clipboard, or download it as a text file."
        )
        render_copy_button(grammar_input, label="Copy current grammar")
        st.download_button(
            "Download grammar as text",
            grammar_input,
            file_name="grammar.txt",
            mime="text/plain",
        )
        if st.button("Run click test", key="button_test"):
            st.success("Button click test passed! The UI is responding to interactions.")
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.subheader("Why these forms matter")
        st.markdown(
            "**CNF** is useful for parsers like CYK and for proving language properties. <br>"
            "**GNF** is useful for top-down parsing and demonstrating terminal-first production structure.",
            unsafe_allow_html=True,
        )
        st.markdown(
            "- CNF rules are either <code>A → BC</code> or <code>A → a</code>.\n"
            "- GNF rules begin with a terminal, like <code>A → aB</code>.\n"
            "- Both forms are important for compiler theory and grammar normalization."
        )
        st.markdown("</div>", unsafe_allow_html=True)

    grammar, errors, start_symbol = parse_grammar(grammar_input)
    if errors:
        with right_column:
            st.markdown("<div class='section-card'>", unsafe_allow_html=True)
            st.subheader("Grammar validation")
            for error in errors:
                st.error(error)
            st.info("Please fix the grammar syntax before conversion.")
            st.markdown("</div>", unsafe_allow_html=True)
        return

    cnf_steps = convert_to_cnf(grammar, start_symbol)
    gnf_steps = convert_to_gnf(grammar, start_symbol)

    with right_column:
        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.subheader("CNF conversion timeline")
        cnf_step_titles = [f"{index + 1}. {step['title']}" for index, step in enumerate(cnf_steps)]
        selected_cnf = st.radio("Inspect CNF stage:", cnf_step_titles, index=0, key="cnf_stage")
        cnf_index = cnf_step_titles.index(selected_cnf)
        current_cnf_step = cnf_steps[cnf_index]
        render_grammar_panel(current_cnf_step["grammar"], current_cnf_step["title"], current_cnf_step["description"])
        if current_cnf_step["diff"]:
            st.markdown("**Changes from previous stage:**")
            show_step_diff(current_cnf_step["diff"])
        st.download_button(
            "Download CNF result",
            download_grammar_text(cnf_steps[-1]["grammar"]),
            file_name="cnf_result.txt",
            mime="text/plain",
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div class='section-card'>", unsafe_allow_html=True)
        st.subheader("GNF conversion timeline")
        gnf_step_titles = [f"{index + 1}. {step['title']}" for index, step in enumerate(gnf_steps)]
        selected_gnf = st.radio("Inspect GNF stage:", gnf_step_titles, index=0, key="gnf_stage")
        gnf_index = gnf_step_titles.index(selected_gnf)
        current_gnf_step = gnf_steps[gnf_index]
        render_grammar_panel(current_gnf_step["grammar"], current_gnf_step["title"], current_gnf_step["description"])
        if current_gnf_step["diff"]:
            st.markdown("**Changes from previous stage:**")
            show_step_diff(current_gnf_step["diff"])
        st.download_button(
            "Download GNF result",
            download_grammar_text(gnf_steps[-1]["grammar"]),
            file_name="gnf_result.txt",
            mime="text/plain",
        )
        st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("<div class='section-card'>", unsafe_allow_html=True)
    st.subheader("How to run this project")
    st.markdown(
        "Install Streamlit with <code>pip install streamlit</code><br>"
        "Then start the app with <code>streamlit run app.py</code>."
        , unsafe_allow_html=True,
    )
    st.markdown("</div>", unsafe_allow_html=True)


if __name__ == "__main__":
    main()
