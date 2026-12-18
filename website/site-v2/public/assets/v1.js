// rift.example, V1 pages: the "Join the team" form and the live numbers of
// the Community page. Both talk to our own server only (/api/join,
// /api/community); nothing is loaded from elsewhere. Without this script the
// form still works (a plain POST answered by a page) and the Community page
// still has its button.
// Source: tools/site_v1.js, copied to assets/v1.js by site_v1.py.
(function () {
  "use strict";
  if (!window.fetch || !document.querySelector) return;

  function ready(fn) {
    if (document.readyState !== "loading") fn();
    else document.addEventListener("DOMContentLoaded", fn);
  }

  // which field an answer of /api/join is about
  var FIELD = { email: "email", discord: "discord", why_short: "why", links: "why", work_links: "links",
    languages: "languages", consent: "consent", account: "email", github: "github",
    account_unavailable: "email", discord_link: "discord" };

  // the Discord account is linked through Discord (/api/oauth/*), not typed
  function setupDiscord(form) {
    var box = form.querySelector("[data-discord-link]");
    if (!box) return;
    var status = document.getElementById("discord-status");
    var connect = document.getElementById("discord-connect");
    if (/[?&]oauth_error=discord/.test(location.search)) {
      status.textContent = status.getAttribute("data-failed");
    }
    // what was already typed survives the trip to Discord (this tab only)
    var key = "rift-join-draft:" + location.pathname;
    try {
      var draft = JSON.parse(sessionStorage.getItem(key) || "null");
      sessionStorage.removeItem(key);
      if (draft) Object.keys(draft).forEach(function (name) {
        var el = form.elements[name];
        if (el && el.type !== "hidden" && el.type !== "checkbox" && !el.value) el.value = draft[name];
      });
    } catch (e) { /* storage off: nothing kept */ }
    connect.addEventListener("click", function () {
      var keep = {};
      Array.prototype.forEach.call(form.elements, function (el) {
        if (el.name && el.value && el.type !== "hidden" && el.type !== "checkbox" && el.name !== "website") keep[el.name] = el.value;
      });
      try { sessionStorage.setItem(key, JSON.stringify(keep)); } catch (e) { /* nothing kept */ }
    });
    fetch("/api/oauth/status", { headers: { "Accept": "application/json" }, credentials: "same-origin" })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        if (!data || !data.providers) return;
        if (!data.providers.discord) {
          // no Discord sign-in on this server: the typed name is used instead
          connect.parentNode.hidden = true;
          status.hidden = true;
          box.querySelector("[data-discord-typed]").hidden = false;
          return;
        }
        var linked = data.connected && data.connected.discord;
        if (linked) {
          status.textContent = status.getAttribute("data-connected").replace("{name}", linked.username);
          connect.textContent = connect.getAttribute("data-change");
        }
      })
      .catch(function () { /* the button still works */ });
  }

  function setupForm(form) {
    var button = form.querySelector("button[type=submit]");
    var msg = document.getElementById("join-msg");
    var label = button.textContent;

    function clearErrors() {
      Array.prototype.forEach.call(form.querySelectorAll("[data-err-for]"), function (p) {
        p.textContent = "";
      });
      Array.prototype.forEach.call(form.querySelectorAll("[aria-invalid]"), function (el) {
        el.removeAttribute("aria-invalid");
      });
    }

    function fail(code, text) {
      var name = FIELD[code];
      var input = name && form.elements[name];
      var slot = name && form.querySelector('[data-err-for="' + name + '"]');
      if (input && slot) {
        slot.textContent = text;
        input.setAttribute("aria-invalid", "true");
        input.focus();
        msg.textContent = "";
        msg.className = "form-msg";
      } else {
        msg.textContent = text;
        msg.className = "form-msg error";
      }
    }

    function done(data) {
      var box = document.createElement("div");
      box.className = "done";
      box.setAttribute("tabindex", "-1");
      var h = document.createElement("h3");
      h.textContent = form.getAttribute("data-done");
      var p = document.createElement("p");
      p.textContent = data.message || "";
      box.appendChild(h);
      box.appendChild(p);
      if (data.reference) {
        var ref = document.createElement("p");
        ref.className = "small";
        ref.textContent = msg.getAttribute("data-ref") + " : " + data.reference;
        box.appendChild(ref);
      }
      form.parentNode.replaceChild(box, form);
      box.focus();
    }

    form.addEventListener("submit", function (event) {
      event.preventDefault();
      clearErrors();
      var data = {};
      Array.prototype.forEach.call(form.elements, function (el) {
        if (!el.name) return;
        data[el.name] = el.type === "checkbox" ? el.checked : el.value;
      });
      button.disabled = true;
      button.textContent = button.getAttribute("data-sending");
      fetch(form.getAttribute("action"), {
        method: "POST",
        headers: { "Content-Type": "application/json", "Accept": "application/json" },
        body: JSON.stringify(data),
        credentials: "same-origin"
      }).then(function (res) {
        return res.json().catch(function () { return {}; });
      }).then(function (reply) {
        if (reply.ok) return done(reply);
        fail(reply.error, reply.message || msg.getAttribute("data-failed"));
      }).catch(function () {
        fail(null, msg.getAttribute("data-failed"));
      }).then(function () {
        button.disabled = false;
        button.textContent = label;
      });
    });
  }

  function setupCommunity(box) {
    fetch("/api/community", { headers: { "Accept": "application/json" } })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        if (!data || !data.ok) return;
        var fmt = function (n) {
          try { return n.toLocaleString(document.documentElement.lang); } catch (e) { return String(n); }
        };
        box.querySelector("[data-members]").textContent = fmt(data.members);
        box.querySelector("[data-online]").textContent = fmt(data.online);
        Array.prototype.forEach.call(box.querySelectorAll("[data-live-count]"), function (el) {
          el.hidden = false;
        });
        box.querySelector("[data-live-wait]").hidden = true;
      })
      .catch(function () { /* the wait text stays: the button still works */ });
  }

  function teamCard(member) {
    var card = document.createElement("li");
    card.className = "card team-member";
    var avatar = document.createElement("span");
    avatar.className = "team-avatar";
    avatar.setAttribute("aria-hidden", "true");
    avatar.textContent = Array.from(member.name)[0].toLocaleUpperCase();
    if (/^\/api\/team\/avatar\/[0-9]+\.png$/.test(member.avatar)) {
      var picture = document.createElement("img");
      picture.alt = "";
      picture.loading = "lazy";
      picture.width = picture.height = 48;
      picture.addEventListener("error", function () { picture.remove(); });
      picture.src = member.avatar;
      avatar.appendChild(picture);
    }
    var name = document.createElement("span");
    name.textContent = member.name;
    if (Array.isArray(member.role_names) && member.role_names.length) {
      var roles = document.createElement("small");
      roles.className = "team-role-names";
      roles.textContent = member.role_names.join(" · ");
      name.appendChild(roles);
    }
    card.append(avatar, name);
    return card;
  }

  function setupTeam(box) {
    var status = box.querySelector("[data-team-status]");
    fetch("/api/team/public", { cache: "no-cache", headers: { "Accept": "application/json" } })
      .then(function (res) {
        if (!res.ok) throw new Error("Team list unavailable");
        return res.json();
      })
      .then(function (data) {
        var shown = false;
        box.querySelectorAll("[data-team-group]").forEach(function (section) {
          var group = data.groups.find(function (item) {
            return item.key === section.getAttribute("data-team-group");
          });
          if (!group || !group.members.length) return;
          var list = section.querySelector("ul");
          group.members.forEach(function (member) { list.appendChild(teamCard(member)); });
          section.hidden = false;
          shown = true;
        });
        status.textContent = shown ? "" : status.getAttribute("data-empty");
        status.hidden = shown;
      })
      .catch(function () {
        status.textContent = status.getAttribute("data-unavailable");
      });
  }

  ready(function () {
    var form = document.getElementById("join-form");
    if (form) { setupForm(form); setupDiscord(form); }
    var live = document.querySelector("[data-community]");
    if (live) setupCommunity(live);
    var team = document.querySelector("[data-team]");
    if (team) setupTeam(team);
  });
})();
