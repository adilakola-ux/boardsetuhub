"""Generate a Blogger-ready interactive MCQ Quiz HTML snippet from JSON."""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path

QUIZ_TEMPLATE = """<div class="bs-quiz" id="bsQuizBox" style="font-family:system-ui,sans-serif;max-width:760px;margin:20px auto;padding:20px;border:1px solid #cbd5e1;border-radius:14px;background:#ffffff;color:#0f172a;">
  <h2 style="margin:0 0 6px;color:#1e3a8a;">__TITLE__</h2>
  <p style="margin:0 0 16px;color:#475569;font-size:14px;">__SUBTITLE__</p>
  <div id="bsQuizQuestions"></div>
  <div style="margin-top:18px;display:flex;gap:12px;align-items:center;flex-wrap:wrap;">
    <button type="button" onclick="bsSubmitQuiz()" style="padding:10px 20px;border:none;border-radius:10px;background:#1e3a8a;color:#fff;font-weight:700;cursor:pointer;">Check Score</button>
    <span id="bsQuizScore" style="font-weight:700;color:#0f766e;"></span>
  </div>
</div>
<script>
(function(){
  const questions = __QUESTIONS_JSON__;
  const root = document.getElementById("bsQuizQuestions");
  questions.forEach((q, qi) => {
    const card = document.createElement("div");
    card.style.cssText = "padding:14px;margin-bottom:12px;border:1px solid #e2e8f0;border-radius:10px;background:#f8fafc;";
    let opts = q.options.map((opt, oi) =>
      `<label style="display:block;margin:6px 0;cursor:pointer;"><input type="radio" name="bs_q_${qi}" value="${oi}" style="margin-right:8px;">${opt}</label>`
    ).join("");
    card.innerHTML = `<div style="font-weight:700;margin-bottom:8px;">Q${qi+1}. ${q.question}</div>${opts}<div id="bs_exp_${qi}" style="display:none;margin-top:8px;font-size:13px;padding:8px 10px;border-radius:8px;"></div>`;
    root.appendChild(card);
  });
  window.bsSubmitQuiz = function(){
    let score = 0;
    questions.forEach((q, qi) => {
      const sel = document.querySelector(`input[name="bs_q_${qi}"]:checked`);
      const exp = document.getElementById(`bs_exp_${qi}`);
      exp.style.display = "block";
      if (sel && Number(sel.value) === q.answer_index) {
        score++;
        exp.style.background = "#dcfce7";
        exp.style.color = "#166534";
        exp.textContent = "Correct! " + (q.explanation || "");
      } else {
        exp.style.background = "#fee2e2";
        exp.style.color = "#991b1b";
        exp.textContent = "Answer: " + q.options[q.answer_index] + (q.explanation ? " — " + q.explanation : "");
      }
    });
    document.getElementById("bsQuizScore").textContent = `Score: ${score} / ${questions.length}`;
  };
})();
</script>
"""


def build_quiz_html(quiz_json: Path, out_html: Path) -> None:
    data = json.loads(quiz_json.read_text(encoding="utf-8"))
    rendered = (
        QUIZ_TEMPLATE.replace("__TITLE__", html.escape(data.get("title", "Practice Quiz")))
        .replace("__SUBTITLE__", html.escape(data.get("subtitle", "BoardSetuHub Practice Test")))
        .replace("__QUESTIONS_JSON__", json.dumps(data.get("questions", []), ensure_ascii=False))
    )
    out_html.parent.mkdir(parents=True, exist_ok=True)
    out_html.write_text(rendered, encoding="utf-8")
    print(f"Generated Blogger quiz HTML -> {out_html}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Blogger-ready interactive MCQ Quiz HTML.")
    parser.add_argument("--input", type=Path, required=True, help="Quiz JSON file")
    parser.add_argument("--out", type=Path, required=True, help="Output HTML file")
    args = parser.parse_args()
    build_quiz_html(args.input, args.out)


if __name__ == "__main__":
    main()
