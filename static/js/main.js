(function () {
  "use strict";

  var $ = function (s, c) {
    return (c || document).querySelector(s);
  };

  var $$ = function (s, c) {
    return Array.prototype.slice.call((c || document).querySelectorAll(s));
  };

  /* MOBILE NAVIGATION */

  var toggle = $("#navToggle"),
    nav = $("#mainNav");

  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      toggle.setAttribute("aria-expanded", open);
    });

    $$("a", nav).forEach(function (a) {
      a.addEventListener("click", function () {
        nav.classList.remove("open");
        toggle.setAttribute("aria-expanded", false);
      });
    });
  }

  /* SCROLL REVEAL */

  var rev = $$(".reveal");

  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(
      function (es) {
        es.forEach(function (e) {
          if (e.isIntersecting) {
            e.target.classList.add("in");
            io.unobserve(e.target);
          }
        });
      },
      { threshold: 0.12 }
    );

    rev.forEach(function (el) {
      io.observe(el);
    });
  } else {
    rev.forEach(function (el) {
      el.classList.add("in");
    });
  }

  /* TOAST NOTIFICATION */

  var toast = $("#toast"),
    tt;

  function showToast(msg) {
    if (!toast) return;

    toast.textContent = msg;
    toast.classList.add("show");

    clearTimeout(tt);

    tt = setTimeout(function () {
      toast.classList.remove("show");
    }, 4200);
  }

  /* SHARED HELPER: POST JSON with the CSRF token */

  function postJSON(url, payload, csrf) {
    return fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": csrf || "",
        "X-Requested-With": "XMLHttpRequest",
      },
      credentials: "same-origin",
      body: JSON.stringify(payload),
    }).then(function (r) {
      return r
        .json()
        .catch(function () {
          return {};
        })
        .then(function (d) {
          return { ok: r.ok && d.ok !== false, status: r.status, d: d };
        });
    });
  }

  /* OTP VERIFICATION (customer chooses phone OR email) */

  function initOtp(form) {
    var box = $("[data-otp]", form);
    var urls = window.BP_OTP;
    if (!box || !urls) return null;

    var hidden = $('input[name="verify_channel"]', box),
      radios = $$('input[name="otp_channel"]', box),
      emailWrap = $(".otp-email-field", box),
      sendBtn = $(".otp-send", box),
      entry = $(".otp-entry", box),
      code = $(".otp-code", box),
      verifyBtn = $(".otp-verify", box),
      resendBtn = $(".otp-resend", box),
      badge = $(".otp-badge", box),
      status = $("[data-otp-status]", box),
      errEl = $('[data-err="otp"]', box),
      csrfEl = $('input[name="csrfmiddlewaretoken"]', form),
      verified = false,
      timer = null;

    function csrf() {
      return csrfEl ? csrfEl.value : "";
    }

    function channel() {
      return hidden.value;
    }

    function targetInput() {
      return $(
        'input[name="' + (channel() === "email" ? "email" : "phone") + '"]',
        form
      );
    }

    function say(text, cls) {
      status.textContent = text || "";
      status.className = "otp-status" + (cls ? " " + cls : "");
    }

    function reset() {
      verified = false;
      clearInterval(timer);
      entry.hidden = true;
      badge.hidden = true;
      sendBtn.hidden = false;
      sendBtn.disabled = false;
      code.value = "";
      errEl.textContent = "";
      say("");
    }

    function syncChannel() {
      var current = "phone";
      radios.forEach(function (r) {
        if (r.checked) current = r.value;
      });
      hidden.value = current;
      if (emailWrap) emailWrap.hidden = current !== "email";
    }

    function cooldown(seconds) {
      var left = seconds;
      clearInterval(timer);

      function paint() {
        if (left <= 0) {
          clearInterval(timer);
          resendBtn.disabled = false;
          resendBtn.textContent = "Resend OTP";
        } else {
          resendBtn.disabled = true;
          resendBtn.textContent = "Resend in " + left + "s";
        }
      }

      paint();
      timer = setInterval(function () {
        left--;
        paint();
      }, 1000);
    }

    function sendOtp() {
      var input = targetInput();
      var value = input ? input.value.trim() : "";

      if (!value) {
        say(
          "Enter your " +
            (channel() === "email" ? "email address" : "phone number") +
            " first.",
          "bad"
        );
        if (input) input.focus();
        return;
      }

      errEl.textContent = "";
      sendBtn.disabled = true;
      resendBtn.disabled = true;
      say("Sending OTP...");

      postJSON(urls.send, { channel: channel(), target: value }, csrf())
        .then(function (res) {
          sendBtn.disabled = false;

          if (res.ok) {
            sendBtn.hidden = true;
            entry.hidden = false;
            code.value = "";
            code.focus();
            say(
              res.d.message +
                (res.d.dev_otp
                  ? " Demo mode - your OTP is " + res.d.dev_otp + "."
                  : ""),
              "ok"
            );
            cooldown(res.d.cooldown || 30);
          } else {
            say(res.d.error || "Could not send the OTP. Please try again.", "bad");

            if (res.status === 429 && res.d.retry_after && res.d.retry_after <= 120) {
              /* a code was already sent to this contact a moment ago and is still valid:
                 show the OTP box again with the remaining wait time */
              sendBtn.hidden = true;
              entry.hidden = false;
              code.focus();
              cooldown(res.d.retry_after);
            } else if (!entry.hidden) {
              resendBtn.disabled = false;
            }
          }
        })
        .catch(function () {
          sendBtn.disabled = false;
          if (!entry.hidden) resendBtn.disabled = false;
          say("Network problem. Please check your connection and try again.", "bad");
        });
    }

    function verifyOtp() {
      var c = code.value.replace(/\s/g, "");

      if (!/^\d{6}$/.test(c)) {
        say("Enter the 6-digit OTP.", "bad");
        code.focus();
        return;
      }

      verifyBtn.disabled = true;

      postJSON(urls.verify, { code: c }, csrf())
        .then(function (res) {
          verifyBtn.disabled = false;

          if (res.ok) {
            verified = true;
            clearInterval(timer);
            entry.hidden = true;
            sendBtn.hidden = true;
            badge.textContent =
              "\u2713 " + (channel() === "email" ? "Email" : "Phone") + " verified";
            badge.hidden = false;
            errEl.textContent = "";

            var formMsg = $("[data-msg]", form);
            if (formMsg && formMsg.classList.contains("bad")) {
              formMsg.textContent = "";
              formMsg.className = "form-msg";
            }

            say("Verified. You can now submit the form.", "ok");
          } else {
            say(res.d.error || "Incorrect OTP. Please try again.", "bad");
            code.select();
          }
        })
        .catch(function () {
          verifyBtn.disabled = false;
          say("Network problem. Please try again.", "bad");
        });
    }

    sendBtn.addEventListener("click", sendOtp);
    resendBtn.addEventListener("click", sendOtp);
    verifyBtn.addEventListener("click", verifyOtp);

    code.addEventListener("input", function () {
      code.value = code.value.replace(/\D/g, "").slice(0, 6);
    });

    code.addEventListener("keydown", function (e) {
      if (e.key === "Enter") {
        e.preventDefault();
        verifyOtp();
      }
    });

    radios.forEach(function (r) {
      r.addEventListener("change", function () {
        syncChannel();
        reset();
      });
    });

    /* changing the phone/email after sending or verifying starts over */
    ["phone", "email"].forEach(function (name) {
      var el = $('input[name="' + name + '"]', form);
      if (el) {
        el.addEventListener("input", function () {
          if (verified || !entry.hidden) reset();
        });
      }
    });

    /* the "reset" event fires before the fields are cleared */
    form.addEventListener("reset", function () {
      setTimeout(function () {
        syncChannel();
        reset();
      }, 0);
    });

    syncChannel();

    return {
      isVerified: function () {
        return verified;
      },
    };
  }

  /* AJAX FORMS (server-side validation) */

  $$(".ajax-form").forEach(function (form) {
    var msg = $("[data-msg]", form);
    var otp = initOtp(form);

    function clearErrors() {
      $$(".field", form).forEach(function (f) {
        f.classList.remove("invalid");
      });

      $$("[data-err]", form).forEach(function (e) {
        e.textContent = "";
      });

      if (msg) {
        msg.textContent = "";
        msg.className = "form-msg";
      }
    }

    function setErrors(errs) {
      Object.keys(errs).forEach(function (k) {
        var el = $('[data-err="' + k + '"]', form);

        if (el) {
          el.textContent = errs[k];

          var field = el.closest(".field");

          if (field) {
            field.classList.add("invalid");
          }
        }
      });
    }

    form.addEventListener("submit", function (ev) {
      ev.preventDefault();

      clearErrors();

      /* the server checks this too; this just saves a round trip */
      if (otp && !otp.isVerified()) {
        setErrors({
          otp: "Please verify your phone number or email with the OTP first.",
        });

        if (msg) {
          msg.textContent = "OTP verification is required before submitting.";
          msg.classList.add("bad");
        }

        return;
      }

      var btn = $('button[type="submit"]', form);

      if (btn) btn.disabled = true;

      fetch(form.action, {
        method: "POST",
        body: new FormData(form),
        headers: {
          "X-Requested-With": "XMLHttpRequest",
        },
        credentials: "same-origin",
      })
        .then(function (r) {
          return r.json().then(function (d) {
            return { ok: r.ok, d: d };
          });
        })
        .then(function (res) {
          if (btn) btn.disabled = false;

          if (res.ok && res.d.ok) {
            form.reset();

            showToast(res.d.message);

            if (msg) {
              msg.textContent = res.d.message;
              msg.classList.add("ok");
            }
          } else {
            setErrors(res.d.errors || {});

            if (msg) {
              msg.textContent = "Please correct the highlighted fields.";

              msg.classList.add("bad");
            }
          }
        })
        .catch(function () {
          if (btn) btn.disabled = false;

          if (msg) {
            msg.textContent = "Something went wrong. Please try again.";

            msg.classList.add("bad");
          }
        });
    });

    /* PHONE NUMBER VALIDATION */

    var ph = $('input[name="phone"]', form);

    if (ph) {
      ph.addEventListener("input", function () {
        ph.value = ph.value.replace(/[^\d+\s-]/g, "");
      });
    }
  });

  /* TESTIMONIAL SLIDER */

  var slides = $$(".t-slide"),
    dots = $$(".t-dot"),
    cur = 0,
    timer;

  function go(n) {
    if (!slides.length) return;

    cur = (n + slides.length) % slides.length;

    slides.forEach(function (s, i) {
      s.classList.toggle("active", i === cur);
    });

    dots.forEach(function (d, i) {
      d.classList.toggle("active", i === cur);
    });
  }

  function auto() {
    clearInterval(timer);

    timer = setInterval(function () {
      go(cur + 1);
    }, 6000);
  }

  if (slides.length) {
    var prev = $("#tPrev");
    var next = $("#tNext");

    if (prev) {
      prev.addEventListener("click", function () {
        go(cur - 1);
        auto();
      });
    }

    if (next) {
      next.addEventListener("click", function () {
        go(cur + 1);
        auto();
      });
    }

    dots.forEach(function (d, i) {
      d.addEventListener("click", function () {
        go(i);
        auto();
      });
    });

    auto();
  }

  /* PROJECT FILTERS */

  var filters = $$(".filter");

  if (filters.length) {
    var cards = $$(".project-card"),
      empty = $("#emptyState");

    filters.forEach(function (b) {
      b.addEventListener("click", function () {
        filters.forEach(function (x) {
          x.classList.remove("active");
        });

        b.classList.add("active");

        var f = b.getAttribute("data-filter"),
          shown = 0;

        cards.forEach(function (c) {
          var match = f === "all" || c.getAttribute("data-category") === f;

          c.classList.toggle("hide", !match);

          if (match) {
            shown++;

            c.style.animation = "none";
            void c.offsetWidth;
            c.style.animation = "";
          }
        });

        if (empty) {
          empty.hidden = shown !== 0;
        }
      });
    });
  }

  /* BUTTON CLICK EFFECT: keeps the orange slide-in visible for a moment after a click/tap */

  var SLIDE_BUTTONS =
    ".btn-pill, .t-arrow, .otp-send, .otp-verify, .otp-resend, .chat-actions button, .chat-input button";

  document.addEventListener("click", function (e) {
    var el = e.target.closest ? e.target.closest(SLIDE_BUTTONS) : null;

    if (!el) return;

    el.classList.add("is-clicked");

    setTimeout(function () {
      el.classList.remove("is-clicked");
    }, 700);
  });

  /* GEMINI AI CHATBOT */

  var fab = $("#chatFab"),
    panel = $("#chatPanel"),
    body = $("#chatBody"),
    chatForm = $("#chatForm"),
    chatInput = $("#chatInput"),
    chatSend = $("#chatSend"),
    chatClose = $("#chatClose");

  if (fab && panel && body && chatForm && chatInput && chatSend) {
    var STORE_KEY = "bp_chat_history",
      MAX_LEN = 500,
      MAX_KEEP = 12,
      busy = false,
      history = [],
      typingEl = null;

    /* conversation history lives for this browser tab (survives page changes) */
    try {
      history = JSON.parse(sessionStorage.getItem(STORE_KEY) || "[]");
      if (!Array.isArray(history)) history = [];
    } catch (e) {
      history = [];
    }

    function saveHistory() {
      history = history.slice(-MAX_KEEP);

      try {
        sessionStorage.setItem(STORE_KEY, JSON.stringify(history));
      } catch (e) {}
    }

    /* escape everything first, then allow only links, bold, bullets, line breaks */
    function escapeHtml(s) {
      return s
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function formatBot(text) {
      var h = escapeHtml(text);

      h = h.replace(
        /\[([^\]]+)\]\((\/(?!\/)[^\s)]*|https?:\/\/[^\s)]+)\)/g,
        '<a href="$2" rel="noopener">$1</a>'
      );
      h = h.replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>");
      h = h.replace(/^\s*[-*]\s+/gm, "\u2022 ");

      return h.replace(/\n/g, "<br>");
    }

    function scrollDown() {
      body.scrollTop = body.scrollHeight;
    }

    function addMessage(type, message) {
      var p = document.createElement("p");

      p.className = type;

      if (type === "bot") p.innerHTML = formatBot(message);
      else p.textContent = message;

      body.appendChild(p);
      scrollDown();

      return p;
    }

    function showTyping() {
      typingEl = document.createElement("p");
      typingEl.className = "bot typing";
      typingEl.innerHTML =
        "<span>AI is typing...</span>" +
        '<span class="dots"><i></i><i></i><i></i></span>';

      body.appendChild(typingEl);
      scrollDown();
    }

    function hideTyping() {
      if (typingEl && typingEl.parentNode) {
        typingEl.parentNode.removeChild(typingEl);
      }

      typingEl = null;
    }

    function setBusy(state) {
      busy = state;
      chatSend.disabled = state;
      chatInput.disabled = state;

      if (!state && !panel.hidden) chatInput.focus();
    }

    var NET_ERR =
      "Network problem. Please check your internet connection and try again.\n" +
      "இணைய இணைப்பு சிக்கல். இணைப்பை சரிபார்த்து மீண்டும் முயற்சிக்கவும்.";

    var GENERIC_ERR =
      "Sorry, something went wrong. Please try again or contact us from the Contact page.\n" +
      "மன்னிக்கவும், ஏதோ தவறு நடந்தது. மீண்டும் முயற்சிக்கவும் அல்லது Contact பக்கத்தில் எங்களைத் தொடர்பு கொள்ளவும்.";

    /* SEND MESSAGE TO GEMINI (through Django) */

    function sendMessage(message) {
      message = (message || "").trim();

      if (!message || busy) return;

      if (message.length > MAX_LEN) {
        addMessage("bot", "Please keep your message under " + MAX_LEN + " characters.");
        return;
      }

      addMessage("me", message);

      chatInput.value = "";
      setBusy(true);
      showTyping();

      var csrfInput = $('input[name="csrfmiddlewaretoken"]', chatForm);
      var csrfToken = csrfInput ? csrfInput.value : "";

      var ctrl = "AbortController" in window ? new AbortController() : null;
      var to = setTimeout(function () {
        if (ctrl) ctrl.abort();
      }, 35000);

      fetch(window.BP_URLS.chatbot, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": csrfToken,
          "X-Requested-With": "XMLHttpRequest",
        },
        credentials: "same-origin",
        body: JSON.stringify({ message: message, history: history.slice(-10) }),
        signal: ctrl ? ctrl.signal : undefined,
      })
        .then(function (r) {
          return r
            .json()
            .catch(function () {
              return {};
            })
            .then(function (d) {
              return { status: r.status, d: d };
            });
        })
        .then(function (res) {
          clearTimeout(to);
          hideTyping();

          if (res.d && res.d.ok && res.d.reply) {
            addMessage("bot", res.d.reply);
            history.push({ role: "user", content: message });
            history.push({ role: "assistant", content: res.d.reply });
            saveHistory();
          } else if (res.status === 403) {
            addMessage("bot", "Your session expired. Please refresh the page and try again.");
          } else {
            addMessage("bot", (res.d && res.d.error) || GENERIC_ERR);
          }

          setBusy(false);
        })
        .catch(function () {
          clearTimeout(to);
          hideTyping();
          addMessage("bot", NET_ERR);
          setBusy(false);
        });
    }

    /* restore this tab's conversation */

    history.forEach(function (m) {
      addMessage(m.role === "user" ? "me" : "bot", m.content);
    });

    /* OPEN / CLOSE */

    fab.addEventListener("click", function () {
      panel.hidden = !panel.hidden;

      if (!panel.hidden) {
        scrollDown();
        chatInput.focus();
      }
    });

    if (chatClose) {
      chatClose.addEventListener("click", function () {
        panel.hidden = true;
      });
    }

    /* the form handles both the Send button and the Enter key */

    chatForm.addEventListener("submit", function (e) {
      e.preventDefault();
      sendMessage(chatInput.value);
    });

    /* QUICK QUESTIONS are just ready-made questions sent to the AI */

    $$(".chat-actions button").forEach(function (button) {
      button.addEventListener("click", function () {
        sendMessage(button.dataset.q);
      });
    });
  }
})();