document.addEventListener("DOMContentLoaded", () => {
  const csrf = form => form.querySelector('[name="csrfmiddlewaretoken"]')?.value || "";
  const sendForm = async form => {
    const response = await fetch(form.action, {
      method: "POST", body: new FormData(form),
      headers: {"X-Requested-With": "XMLHttpRequest", "X-CSRFToken": csrf(form)}
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.error || "Не удалось выполнить действие.");
    return data;
  };

  document.querySelectorAll(".like-form").forEach(form => form.addEventListener("submit", async event => {
    event.preventDefault();
    const button = form.querySelector(".like-button"), card = form.closest(".post-card");
    if (button.disabled) return;
    button.disabled = true;
    try {
      const data = await sendForm(form);
      button.classList.toggle("is-liked", data.liked);
      button.setAttribute("aria-pressed", String(data.liked));
      card.querySelector(".like-count").textContent = `${data.count} отметок «Нравится»`;
    } catch (error) { alert(error.message); }
    finally { button.disabled = false; }
  }));

  document.querySelectorAll(".ajax-comment-form").forEach(form => form.addEventListener("submit", async event => {
    event.preventDefault();
    const input = form.querySelector('input[name="text"]'), submit = form.querySelector("button");
    if (!input.value.trim() || submit.disabled) return;
    submit.disabled = true;
    try {
      const data = await sendForm(form), row = document.createElement("p");
      row.className = "comment";
      const username = document.createElement("b"); username.textContent = data.username;
      row.append(username, document.createTextNode(" " + data.text));
      form.closest(".post-card").querySelector(".comments-list").append(row);
      input.value = "";
    } catch (error) { alert(error.message); }
    finally { submit.disabled = false; }
  }));

  const dataNode = document.getElementById("stories-data"), viewer = document.getElementById("story-viewer");
  if (!dataNode || !viewer) return;
  const stories = JSON.parse(dataNode.textContent || "[]");
  const viewedKey = `mygram-viewed-stories-${document.body.dataset.userId}`;
  const getViewed = () => { try { return new Set(JSON.parse(localStorage.getItem(viewedKey) || "[]")); } catch (_) { return new Set(); } };
  const viewed = getViewed();
  const refreshStoryBadges = () => document.querySelectorAll(".story-open[data-story-ids]").forEach(button => {
    const ids = button.dataset.storyIds.split(",").filter(Boolean);
    button.classList.toggle("seen", ids.length > 0 && ids.every(id => viewed.has(id)));
  });
  refreshStoryBadges();
  const stage = document.getElementById("story-stage"), caption = document.getElementById("story-caption");
  const progress = document.getElementById("story-progress"), username = document.getElementById("story-username");
  const avatar = document.getElementById("story-avatar"), time = document.getElementById("story-time");
  let current = 0, timer = null, progressTimer = null, startedAt = 0;
  const duration = 7000;
  const stop = () => { clearTimeout(timer); clearInterval(progressTimer); };
  const close = () => {
    stop(); viewer.classList.remove("is-open"); viewer.setAttribute("aria-hidden", "true");
    stage.replaceChildren(); document.body.classList.remove("story-lock");
  };
  const next = () => { current++; if (current >= stories.length) close(); else render(); };
  const previous = () => { current = Math.max(0, current - 1); render(); };
  function render() {
    stop();
    if (!stories[current]) return close();
    const item = stories[current];
    viewed.add(String(item.id));
    localStorage.setItem(viewedKey, JSON.stringify([...viewed]));
    refreshStoryBadges();
    username.textContent = item.username; time.textContent = item.created;
    avatar.textContent = item.username.slice(0,1).toUpperCase();
    if (item.avatar) { avatar.textContent = ""; const img = document.createElement("img"); img.src = item.avatar; avatar.append(img); }
    caption.textContent = item.caption || "";
    stage.replaceChildren();
    let media;
    if (item.type === "video") {
      media = document.createElement("video"); media.src = item.url; media.autoplay = true; media.playsInline = true; media.controls = true;
      media.addEventListener("ended", next, {once:true});
    } else { media = document.createElement("img"); media.src = item.url; media.alt = "История пользователя " + item.username; }
    stage.append(media);
    progress.replaceChildren();
    const bar = document.createElement("span"), fill = document.createElement("i"); bar.append(fill); progress.append(bar);
    startedAt = Date.now();
    progressTimer = setInterval(() => { fill.style.width = Math.min(100, (Date.now()-startedAt)/duration*100) + "%"; }, 50);
    timer = setTimeout(next, duration);
  }
  document.querySelectorAll(".story-open").forEach(button => button.addEventListener("click", () => {
    current = stories.findIndex(s => s.username === button.dataset.storyUser);
    if (current < 0) return;
    viewer.classList.add("is-open"); viewer.setAttribute("aria-hidden", "false");
    document.body.classList.add("story-lock"); render();
  }));
  document.querySelectorAll("[data-story-close]").forEach(el => el.addEventListener("click", close));
  document.getElementById("story-next").addEventListener("click", next);
  document.getElementById("story-prev").addEventListener("click", previous);
  document.addEventListener("keydown", event => {
    if (!viewer.classList.contains("is-open")) return;
    if (event.key === "Escape") close();
    if (event.key === "ArrowRight") next();
    if (event.key === "ArrowLeft") previous();
  });
});
