/**
 * CareerCompass Adaptive Testing Frontend Engine
 * Communicates with backend CAT assessment service to dynamically fetch, display,
 * auto-save, and score adaptive problem-solving questions.
 */

class AdaptiveTestUI {
  constructor(attemptId, csrfToken) {
    this.attemptId = attemptId;
    this.csrfToken = csrfToken;
    this.currentQuestionId = null;
    this.selectedOption = null;
    this.timerInterval = null;
    this.timeLeft = 60;
    this.startTime = Date.now();

    // DOM Elements
    this.testBoxEl = document.getElementById("test-interface-box");
    this.completionScreenEl = document.getElementById("completion-screen");
    this.finalScoreDisplayEl = document.getElementById("final-score-display");
    this.finalSummaryDisplayEl = document.getElementById("final-summary-display");

    this.questionCategoryEl = document.getElementById("question-category");
    this.difficultyBadgeEl = document.getElementById("difficulty-badge");
    this.questionProgressTextEl = document.getElementById("question-progress-text");
    this.progressBarFillEl = document.getElementById("progress-bar-fill");
    this.timerCountdownEl = document.getElementById("timer-countdown");
    this.questionTextEl = document.getElementById("question-text");
    this.optionsContainerEl = document.getElementById("options-container");
    this.submitBtnEl = document.getElementById("submit-answer-btn");
    this.feedbackCardEl = document.getElementById("feedback-card");
    this.feedbackTextEl = document.getElementById("feedback-text");
    this.nextQuestionBtnEl = document.getElementById("next-question-btn");

    this.init();
  }

  init() {
    this.submitBtnEl.addEventListener("click", () => this.submitAnswer());
    this.nextQuestionBtnEl.addEventListener("click", () => this.fetchNextQuestion());
    this.fetchNextQuestion();
  }

  async fetchNextQuestion() {
    this.resetState();
    try {
      const res = await fetch(`/assessment/aptitude/question/${this.attemptId}`);
      const data = await res.json();

      if (data.completed) {
        this.showCompletionScreen(data);
        return;
      }

      this.currentQuestionId = data.question_id;
      this.startTime = Date.now();
      this.timeLeft = data.time_limit || 60;

      // Update Header Info
      this.questionCategoryEl.innerText = data.category;
      this.updateDifficultyBadge(data.difficulty);
      
      const currentNum = (data.questions_answered || 0) + 1;
      const totalNum = data.target_questions || 10;
      this.questionProgressTextEl.innerText = `Question ${currentNum} of ${totalNum}`;
      this.progressBarFillEl.style.width = `${((currentNum) / totalNum) * 100}%`;

      // Render Question Text
      this.questionTextEl.innerText = data.question_text;

      // Render Options
      this.optionsContainerEl.innerHTML = "";
      data.options.forEach((opt, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "option-btn";
        btn.innerHTML = `<span><strong>${String.fromCharCode(65 + idx)}.</strong> ${opt}</span> <span style="color: var(--text-subtle); font-size: 0.85rem;">○</span>`;
        btn.addEventListener("click", () => this.selectOption(btn, opt));
        this.optionsContainerEl.appendChild(btn);
      });

      // Restore auto-saved draft if present
      const saved = localStorage.getItem(`draft_opt_${this.attemptId}_${this.currentQuestionId}`);
      if (saved) {
        const matchingBtn = Array.from(this.optionsContainerEl.children).find(b => b.innerText.includes(saved));
        if (matchingBtn) this.selectOption(matchingBtn, saved);
      }

      this.startTimer();
    } catch (err) {
      console.error("Error fetching question:", err);
    }
  }

  selectOption(btnEl, optionText) {
    document.querySelectorAll(".option-btn").forEach(b => {
      b.classList.remove("selected");
      const icon = b.querySelector("span:last-child");
      if (icon) icon.innerText = "○";
    });

    btnEl.classList.add("selected");
    const icon = btnEl.querySelector("span:last-child");
    if (icon) icon.innerText = "●";

    this.selectedOption = optionText;
    this.submitBtnEl.disabled = false;

    // Auto-save local draft
    if (this.currentQuestionId) {
      localStorage.setItem(`draft_opt_${this.attemptId}_${this.currentQuestionId}`, optionText);
    }
  }

  startTimer() {
    clearInterval(this.timerInterval);
    this.updateTimerDisplay();
    this.timerInterval = setInterval(() => {
      this.timeLeft--;
      this.updateTimerDisplay();
      if (this.timeLeft <= 0) {
        clearInterval(this.timerInterval);
        this.submitAnswer(true);
      }
    }, 1000);
  }

  updateTimerDisplay() {
    const mins = Math.floor(this.timeLeft / 60);
    const secs = this.timeLeft % 60;
    this.timerCountdownEl.innerText = `${mins}:${secs < 10 ? "0" : ""}${secs}`;
    if (this.timeLeft <= 10) {
      this.timerCountdownEl.style.color = "var(--danger)";
    } else {
      this.timerCountdownEl.style.color = "var(--text-primary)";
    }
  }

  updateDifficultyBadge(level) {
    const badges = {
      1: { text: "Level 1: Foundational", class: "badge-cyan" },
      2: { text: "Level 2: Moderate", class: "badge-indigo" },
      3: { text: "Level 3: Advanced", class: "badge-amber" }
    };
    const b = badges[level] || badges[2];
    this.difficultyBadgeEl.className = `badge ${b.class}`;
    this.difficultyBadgeEl.innerText = b.text;
  }

  async submitAnswer(isTimeout = false) {
    clearInterval(this.timerInterval);
    this.submitBtnEl.disabled = true;

    const timeSpent = Math.max(1, Math.round((Date.now() - this.startTime) / 1000));
    const chosen = this.selectedOption || (isTimeout ? "[TIMEOUT_NO_ANSWER]" : "");

    // Clear local draft
    if (this.currentQuestionId) {
      localStorage.removeItem(`draft_opt_${this.attemptId}_${this.currentQuestionId}`);
    }

    try {
      const res = await fetch("/assessment/aptitude/submit", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": this.csrfToken
        },
        body: JSON.stringify({
          attempt_id: this.attemptId,
          question_id: this.currentQuestionId,
          chosen_option: chosen,
          time_spent_sec: timeSpent
        })
      });

      const data = await res.json();

      this.feedbackCardEl.style.display = "block";
      this.submitBtnEl.style.display = "none";

      if (data.is_correct) {
        this.feedbackCardEl.className = "alert alert-success";
        this.feedbackTextEl.innerHTML = `<strong>✓ Correct!</strong> ${data.explanation}`;
      } else {
        this.feedbackCardEl.className = "alert alert-danger";
        this.feedbackTextEl.innerHTML = `<strong>✗ Incorrect.</strong> Correct Answer: <em>${data.correct_answer}</em><br><br>${data.explanation}`;
      }

      if (data.completed) {
        this.nextQuestionBtnEl.innerText = "View Final Summary & Score →";
        this.nextQuestionBtnEl.onclick = () => this.showCompletionScreen(data);
      } else {
        this.nextQuestionBtnEl.innerText = "Next Adaptive Question →";
      }
    } catch (err) {
      console.error("Error submitting answer:", err);
      this.submitBtnEl.disabled = false;
    }
  }

  showCompletionScreen(data) {
    if (this.testBoxEl) this.testBoxEl.style.display = "none";
    if (this.completionScreenEl) {
      this.completionScreenEl.style.display = "block";
      if (this.finalScoreDisplayEl && data.result_score !== undefined) {
        this.finalScoreDisplayEl.innerText = `${data.result_score}/100`;
      }
    } else {
      window.location.href = data.redirect_url || "/assessment/results";
    }
  }

  resetState() {
    this.selectedOption = null;
    this.submitBtnEl.disabled = true;
    this.submitBtnEl.style.display = "inline-flex";
    this.feedbackCardEl.style.display = "none";
  }
}
