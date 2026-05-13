"""Theme Kit — Detroit brand CSS, Gradio theme, and header HTML.

Centralizes all visual styling for the Detroit Health Policy Copilot.
Edit this file to change branding, colors, fonts, or layout CSS without
touching any logic modules.

Usage::

    from detroit_kits.theme import DETROIT_THEME, APP_CSS, HEADER_HTML, ENTER_TO_SEND_JS

    app.launch(theme=DETROIT_THEME, css=APP_CSS, js=ENTER_TO_SEND_JS)
"""

import gradio as gr


# ---------------------------------------------------------------------------
# Header bar HTML
# ---------------------------------------------------------------------------
HEADER_HTML = """
<div class="detroit-header">
  <img src="https://detroitmi.gov/themes/custom/detroitminew/logo.svg"
       alt="City of Detroit" class="detroit-logo" />
  <div class="detroit-title-wrap">
    <h1>Detroit Health Policy Copilot</h1>
    <p>Agentic research &middot; Mayor &amp; City Council</p>
  </div>
</div>
"""


# ---------------------------------------------------------------------------
# CSS — ChatGPT / Copilot-style layout + Detroit brand palette
# ---------------------------------------------------------------------------
APP_CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;700;900&family=Roboto:ital,wght@0,400;0,500;0,700;1,400&family=Roboto+Condensed:wght@700&family=Roboto+Serif:ital,wght@0,400;0,700;1,400&display=swap');

:root {
  --spirit-green:  #279989;
  --city-green:    #004445;
  --light-green:   #9FD5B3;
  --rise-blue:     #1D3A6B;
  --accent-yellow: #FEB70D;
  --ink:           #0f1f1f;
  --muted:         #4b5f5f;
  --card:          #ffffff;
  --bg:            #f7faf9;
}

/* ══════════════════════════════════════════
   GLOBAL — full-width responsive layout
   ══════════════════════════════════════════ */
.gradio-container {
  font-family: 'Roboto', sans-serif !important;
  color: var(--ink) !important;
  background: var(--bg) !important;
  max-width: 100% !important;
  padding: 0 !important;
}
.gradio-container > .main {
  max-width: 100% !important;
  padding: 0 24px !important;
}

/* All headings — Montserrat */
h1, h2, h3, h4, h5, h6 {
  font-family: 'Montserrat', sans-serif !important;
  color: var(--city-green) !important;
}
/* All labels — Montserrat */
label, .label-wrap, .tab-nav button {
  font-family: 'Montserrat', sans-serif !important;
}
/* Links — Spirit Green */
a { color: var(--spirit-green) !important; }
a:hover { color: var(--city-green) !important; }

/* ══════════════════════════════════════════
   HEADER BAR
   ══════════════════════════════════════════ */
.detroit-header {
  display: flex; align-items: center; gap: 12px;
  padding: 8px 24px;
  border-bottom: 3px solid var(--city-green);
  background: #fff;
  margin: 0 -24px;
}
.detroit-logo { width: 44px; height: auto; }
.detroit-title-wrap { flex: 1; }
.detroit-title-wrap h1 {
  margin: 0; font-family: 'Montserrat', sans-serif;
  font-weight: 900; font-size: 1.15rem; color: var(--city-green) !important;
}
.detroit-title-wrap p {
  margin: 0; font-size: .82rem; color: var(--muted);
  font-family: 'Roboto', sans-serif;
}

/* ══════════════════════════════════════════
   CHAT TRANSCRIPT
   ══════════════════════════════════════════ */
#policy-chat {
  border: none !important;
  background: transparent !important;
}
#policy-chat > label, #policy-chat .label-wrap span {
  font-family: 'Montserrat', sans-serif !important;
  font-weight: 700 !important;
  color: var(--city-green) !important;
}

/* ── Single scroll: kill every nested scrollbar, keep only one ── */
#policy-chat,
#policy-chat > *,
#policy-chat * {
  max-height: none !important;
}
#policy-chat > div {
  overflow-y: auto !important;
  overflow-x: hidden !important;
}
#policy-chat > div * {
  overflow: visible !important;
}
#policy-chat pre {
  overflow-x: auto !important;  /* keep code blocks horizontally scrollable */
}

/* ── Bot message bubbles ── */
.message.bot .message-bubble-border {
  border-color: var(--light-green) !important;
}
.message.bot .md {
  font-family: 'Roboto', sans-serif !important;
  color: var(--ink) !important;
}
.message.bot .md h1, .message.bot .md h2, .message.bot .md h3 {
  font-family: 'Montserrat', sans-serif !important;
  color: var(--city-green) !important;
}
.message.bot .md strong {
  color: var(--city-green) !important;
}
.message.bot .md a {
  color: var(--spirit-green) !important;
}
.message.bot .md code {
  background: rgba(39,153,137,.08) !important;
  color: var(--city-green) !important;
  border-radius: 4px;
}
.message.bot .md pre {
  background: var(--city-green) !important;
  color: var(--light-green) !important;
  border-radius: 8px;
}

/* ── User message bubbles ── */
.message.user .message-bubble-border {
  background: var(--rise-blue) !important;
  border-color: var(--rise-blue) !important;
}
.message.user .md {
  color: #fff !important;
  font-family: 'Roboto', sans-serif !important;
}

/* ══════════════════════════════════════════
   SUGGESTION CHIPS
   ══════════════════════════════════════════ */
.suggestion-chips { gap: 6px !important; flex-wrap: wrap !important; margin-bottom: 2px !important; }
.suggestion-chips button {
  font-family: 'Roboto', sans-serif !important;
  font-size: .82rem !important; font-weight: 500 !important;
  color: var(--rise-blue) !important;
  background: #fff !important;
  border: 1px solid rgba(29,58,107,.18) !important;
  border-radius: 20px !important;
  padding: 6px 14px !important;
  white-space: normal !important; text-align: left !important;
  min-height: 0 !important; line-height: 1.35 !important;
  cursor: pointer; transition: border-color .15s, box-shadow .15s;
}
.suggestion-chips button:hover {
  border-color: var(--accent-yellow) !important;
  box-shadow: 0 0 0 2px rgba(254,183,13,.25);
}

/* ══════════════════════════════════════════
   INPUT BAR
   ══════════════════════════════════════════ */
.input-bar { align-items: flex-end !important; gap: 8px !important; }
#chat-input { flex: 1 1 auto !important; }
#chat-input textarea {
  font-family: 'Roboto', sans-serif !important;
  font-size: .95rem !important;
  border: 1.5px solid rgba(0,68,69,.22) !important;
  border-radius: 12px !important;
  padding: 12px 14px !important;
  min-height: 52px !important;
  resize: none !important;
  background: #fff !important;
  transition: border-color .15s, box-shadow .15s;
}
#chat-input textarea:focus {
  border-color: var(--spirit-green) !important;
  box-shadow: 0 0 0 3px rgba(39,153,137,.15) !important;
}

/* ══════════════════════════════════════════
   ACTION BUTTONS
   ══════════════════════════════════════════ */
#send-btn {
  font-family: 'Montserrat', sans-serif !important;
  font-weight: 700 !important; font-size: .9rem !important;
  background: var(--city-green) !important;
  color: #fff !important; border: none !important;
  border-radius: 12px !important;
  min-width: 80px !important; min-height: 52px !important;
  transition: background .15s;
}
#send-btn:hover { background: var(--spirit-green) !important; }
#clear-btn {
  font-family: 'Montserrat', sans-serif !important;
  font-weight: 700 !important; font-size: .9rem !important;
  background: #fff !important;
  color: var(--city-green) !important;
  border: 1.5px solid rgba(0,68,69,.2) !important;
  border-radius: 12px !important;
  min-width: 72px !important; min-height: 52px !important;
  transition: border-color .15s;
}
#clear-btn:hover { border-color: var(--spirit-green) !important; }

/* ══════════════════════════════════════════
   SIDE PANEL TABS
   ══════════════════════════════════════════ */
#side-tabs {
  border: 1px solid rgba(0,68,69,.1);
  border-radius: 10px; overflow: hidden;
}
#side-tabs .tab-nav {
  background: var(--bg) !important;
  border-bottom: 2px solid rgba(0,68,69,.08);
}
#side-tabs .tab-nav button {
  font-family: 'Montserrat', sans-serif !important;
  font-weight: 600 !important; font-size: .85rem !important;
  color: var(--muted) !important;
  border: none !important;
  transition: color .15s, background .15s;
}
#side-tabs .tab-nav button.selected {
  color: #fff !important;
  background: var(--rise-blue) !important;
}
#side-tabs .tab-nav button:hover:not(.selected) {
  color: var(--city-green) !important;
}

/* ══════════════════════════════════════════
   SOURCE TRACE CARDS
   ══════════════════════════════════════════ */
.source-card {
  background: var(--card); border-radius: 10px;
  padding: 10px 12px; margin-bottom: 10px;
  border-left: 5px solid var(--light-green);
  box-shadow: 0 2px 6px rgba(0,0,0,.04);
}
.source-card.status-success { border-left-color: var(--spirit-green); }
.source-card.status-no_data { border-left-color: var(--accent-yellow); }
.source-card.status-error   { border-left-color: #b3261e; }
.source-title {
  font-family: 'Montserrat', sans-serif;
  font-weight: 700; color: var(--city-green); margin-bottom: 4px;
}
.source-meta  { font-size: .88rem; color: var(--muted); margin-bottom: 2px; font-family: 'Roboto', sans-serif; }
.source-meta code {
  font-size: .8rem; background: rgba(0,68,69,.06); padding: 1px 5px;
  border-radius: 3px; color: var(--city-green);
}
.source-status-badge {
  display: inline-block; padding: 1px 8px; border-radius: 10px;
  font-family: 'Montserrat', sans-serif; font-weight: 700;
  font-size: .75rem; text-transform: uppercase; letter-spacing: .03em;
}
.source-status-badge.status-success { background: rgba(39,153,137,.12); color: var(--spirit-green); }
.source-status-badge.status-no_data { background: rgba(254,183,13,.12); color: #b58a00; }
.source-status-badge.status-error   { background: rgba(179,38,30,.1); color: #b3261e; }
.source-link {
  display: inline-block; margin-top: 4px;
  font-family: 'Montserrat', sans-serif; font-weight: 600;
  font-size: .82rem; color: var(--spirit-green) !important;
  text-decoration: none;
}
.source-link:hover { color: var(--city-green) !important; text-decoration: underline; }
.source-url   { font-size: .76rem; color: #6b7b7b; word-break: break-all; font-family: 'Roboto', sans-serif; }
.source-notes { font-size: .82rem; color: #7d1f1f; font-family: 'Roboto', sans-serif; margin-top: 4px; }

.panel-empty {
  padding: 14px; border: 1px dashed rgba(0,68,69,.2);
  border-radius: 8px; color: var(--muted); background: #fff;
  font-family: 'Roboto', sans-serif;
}

/* ══════════════════════════════════════════
   SCROLLBAR — Detroit brand
   ══════════════════════════════════════════ */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: var(--bg); }
::-webkit-scrollbar-thumb { background: var(--light-green); border-radius: 3px; }
::-webkit-scrollbar-thumb:hover { background: var(--spirit-green); }

/* ── Focus ring — Spirit Green everywhere ── */
*:focus-visible {
  outline: 2px solid var(--spirit-green) !important;
  outline-offset: 2px;
}
"""


# ---------------------------------------------------------------------------
# Detroit-branded Gradio theme (extends Soft)
# ---------------------------------------------------------------------------
DETROIT_THEME = gr.themes.Soft(
    primary_hue=gr.themes.Color(
        c50="#f0faf8", c100="#d3f0ea", c200="#9FD5B3",
        c300="#6bc4af", c400="#279989", c500="#279989",
        c600="#004445", c700="#004445", c800="#002b2c",
        c900="#001a1b", c950="#000d0e",
    ),
    secondary_hue=gr.themes.Color(
        c50="#eef2f9", c100="#d4dced", c200="#a9b9db",
        c300="#7e96c9", c400="#5373b7", c500="#1D3A6B",
        c600="#1a3460", c700="#162d55", c800="#12264a",
        c900="#0d1f3f", c950="#091834",
    ),
    neutral_hue=gr.themes.Color(
        c50="#f7faf9", c100="#eef3f1", c200="#dce6e3",
        c300="#c0d1cd", c400="#8aa8a1", c500="#4b5f5f",
        c600="#3d4f4f", c700="#2f3f3f", c800="#1f2f2f",
        c900="#0f1f1f", c950="#080f0f",
    ),
    font=["Roboto", "sans-serif"],
    font_mono=["Roboto Condensed", "monospace"],
).set(
    body_background_fill="#f7faf9",
    block_background_fill="#ffffff",
    block_border_width="0px",
    button_primary_background_fill="#004445",
    button_primary_background_fill_hover="#279989",
    button_primary_text_color="#ffffff",
    button_secondary_background_fill="#ffffff",
    button_secondary_text_color="#004445",
    button_secondary_border_color="#004445",
    input_border_color="#9FD5B3",
    input_border_color_focus="#279989",
    link_text_color="#279989",
    link_text_color_hover="#004445",
)


# ---------------------------------------------------------------------------
# Enter = send, Shift+Enter = newline (injected via launch js param)
# ---------------------------------------------------------------------------
ENTER_TO_SEND_JS = """
() => {
  function bind(ta) {
    if (!ta || ta.dataset.enterBound) return;
    ta.dataset.enterBound = 'true';
    ta.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        e.stopImmediatePropagation();
        const btn = document.querySelector('#send-btn');
        if (btn) btn.click();
      }
    }, true);
  }
  const ta = document.querySelector('#chat-input textarea');
  if (ta) bind(ta);
  new MutationObserver(() => {
    const ta = document.querySelector('#chat-input textarea');
    bind(ta);
  }).observe(document.body, {childList: true, subtree: true});
}
"""
