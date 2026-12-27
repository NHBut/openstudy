const PAGE_SIZE = 9;
let state = {
  offset: 0,
  total: 0,
  itemsById: {},
  activeResourceId: null,
  authMode: "login",
  token: localStorage.getItem("openstudy_token") || "",
  user: JSON.parse(localStorage.getItem("openstudy_user") || "null"),
};

const el = (id) => document.getElementById(id);

function authHeaders() {
  return state.token ? { Authorization: `Bearer ${state.token}` } : {};
}

function updateAuthUI() {
  const loggedIn = Boolean(state.token && state.user);
  el("btn-open-auth").classList.toggle("hidden", loggedIn);
  el("user-pill").classList.toggle("hidden", !loggedIn);
  el("mine-toggle-wrap").classList.toggle("hidden", !loggedIn);
  el("btn-open-mod").classList.toggle("hidden", !(loggedIn && state.user.role === "moderator"));
  el("comment-form").classList.toggle("hidden", !loggedIn);
  el("btn-login-to-comment").classList.toggle("hidden", loggedIn);
  if (!loggedIn) {
    el("filter-mine").checked = false;
  }
  if (loggedIn) {
    el("user-name").textContent = `${state.user.full_name} (${state.user.role})`;
  }
}

async function loadStats() {
  const res = await fetch("/api/stats");
  if (!res.ok) return;
  const data = await res.json();
  el("stat-resources").textContent = data.total_resources;
  el("stat-votes").textContent = data.total_votes;
  el("stat-comments").textContent = data.total_comments;
  el("stat-users").textContent = data.total_users;
}

async function loadMeta() {
  const res = await fetch("/api/resources/meta");
  if (!res.ok) return;
  const data = await res.json();
  fillSelect("filter-subject", data.subjects, "Tất cả môn học");
  fillSelect("filter-grade", data.grade_levels, "Tất cả cấp học");
  fillSelect("filter-type", data.resource_types, "Tất cả loại");
}

function fillSelect(id, items, defaultLabel) {
  const select = el(id);
  const current = select.value;
  select.innerHTML = `<option value="">${defaultLabel}</option>`;
  items.forEach((item) => {
    const opt = document.createElement("option");
    opt.value = item;
    opt.textContent = item;
    select.appendChild(opt);
  });
  select.value = current;
}

async function loadResources() {
  const params = new URLSearchParams({
    limit: String(PAGE_SIZE),
    offset: String(state.offset),
    sort: el("filter-sort").value,
  });
  const q = el("search-input").value.trim();
  const subject = el("filter-subject").value;
  const grade = el("filter-grade").value;
  const type = el("filter-type").value;
  const mine = el("filter-mine").checked;
  if (q) params.set("q", q);
  if (subject) params.set("subject", subject);
  if (grade) params.set("grade_level", grade);
  if (type) params.set("resource_type", type);
  if (mine && state.token) params.set("mine", "true");

  const res = await fetch(`/api/resources?${params.toString()}`, { headers: authHeaders() });
  const data = await res.json();
  state.total = data.total;
  state.itemsById = Object.fromEntries(data.items.map((item) => [item.id, item]));
  renderResources(data.items);
  renderPagination();
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function renderResources(items) {
  const grid = el("resource-grid");
  el("result-count").textContent = `Hiển thị ${items.length} / ${state.total} tài liệu mở`;
  if (items.length === 0) {
    grid.innerHTML = `<p style="color:#475569">Chưa tìm thấy tài liệu phù hợp. Hãy thử từ khóa khác hoặc đóng góp tài liệu mới!</p>`;
    return;
  }

  grid.innerHTML = items
    .map((item) => {
      const canEdit = state.user && (state.user.id === item.author_id || state.user.role === "moderator");
      return `
        <article class="card">
          <div class="card-badges">
            <span class="badge badge-subject">${escapeHtml(item.subject)}</span>
            <span class="badge">${escapeHtml(item.grade_level)}</span>
            <span class="badge">${escapeHtml(item.resource_type)}</span>
          </div>
          <h3><a href="${escapeHtml(item.url)}" target="_blank" rel="noopener">${escapeHtml(item.title)} ↗</a></h3>
          <p class="card-desc">${escapeHtml(item.description)}</p>
          <div class="card-footer">
            <span>Chia sẻ bởi ${escapeHtml(item.author_name)}</span>
            <div class="card-actions">
              <button class="vote-btn ${item.user_voted ? "voted" : ""}" onclick="toggleVote(${item.id})">
                ▲ ${item.vote_count}
              </button>
              <button class="btn-link" onclick="openDetail(${item.id})">Thảo luận</button>
              <button class="btn-link" onclick="reportResource(${item.id})">Báo lỗi</button>
              ${canEdit ? `<button class="btn-link" onclick="openEdit(${item.id})">Sửa</button>` : ""}
              ${canEdit ? `<button class="btn-link" style="color:#dc2626" onclick="deleteResource(${item.id})">Xóa</button>` : ""}
            </div>
          </div>
        </article>
      `;
    })
    .join("");
}

function renderPagination() {
  const page = Math.floor(state.offset / PAGE_SIZE) + 1;
  const maxPage = Math.max(1, Math.ceil(state.total / PAGE_SIZE));
  el("page-info").textContent = `Trang ${page} / ${maxPage}`;
  el("btn-prev").disabled = state.offset === 0;
  el("btn-next").disabled = state.offset + PAGE_SIZE >= state.total;
}

window.toggleVote = async (resourceId) => {
  if (!state.token) {
    el("auth-dialog").showModal();
    return;
  }
  const res = await fetch(`/api/resources/${resourceId}/vote`, {
    method: "POST",
    headers: authHeaders(),
  });
  if (res.ok) {
    await loadResources();
    await loadStats();
  }
};

window.openEdit = (resourceId) => {
  const item = state.itemsById[resourceId];
  if (!item) return;
  el("res-edit-id").value = String(item.id);
  el("share-title").textContent = "Chỉnh sửa tài liệu";
  el("share-submit").textContent = "Lưu thay đổi";
  el("res-title").value = item.title;
  el("res-subject").value = item.subject;
  el("res-grade").value = item.grade_level;
  el("res-type").value = item.resource_type;
  el("res-url").value = item.url;
  el("res-desc").value = item.description;
  el("share-error").classList.add("hidden");
  el("share-dialog").showModal();
};

window.openDetail = async (resourceId) => {
  const item = state.itemsById[resourceId];
  if (!item) return;
  state.activeResourceId = resourceId;
  el("detail-title").textContent = item.title;
  el("detail-desc").textContent = item.description;
  el("detail-url").href = item.url;
  el("detail-meta").textContent = `${item.subject} • ${item.grade_level} • Chia sẻ bởi ${item.author_name}`;
  await loadComments(resourceId);
  el("detail-dialog").showModal();
};

async function loadComments(resourceId) {
  const res = await fetch(`/api/resources/${resourceId}/comments`);
  const list = el("comment-list");
  if (!res.ok) {
    list.innerHTML = "<p>Không thể tải bình luận.</p>";
    return;
  }
  const comments = await res.json();
  if (comments.length === 0) {
    list.innerHTML = "<p style='color:#475569; font-size:0.875rem;'>Chưa có nhận xét nào. Hãy là người đầu tiên chia sẻ ghi chú!</p>";
    return;
  }
  list.innerHTML = comments
    .map((c) => {
      const canDelete = state.user && (state.user.id === c.author_id || state.user.role === "moderator");
      return `
        <div class="mod-item">
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <strong>${escapeHtml(c.author_name)}</strong>
            ${canDelete ? `<button class="btn-link" style="color:#dc2626" onclick="deleteComment(${c.id})">Xóa</button>` : ""}
          </div>
          <span>${escapeHtml(c.content)}</span>
        </div>
      `;
    })
    .join("");
}

window.deleteComment = async (commentId) => {
  const res = await fetch(`/api/comments/${commentId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (res.ok && state.activeResourceId) {
    await loadComments(state.activeResourceId);
    await loadStats();
  }
};

window.reportResource = async (resourceId) => {
  if (!state.token) {
    el("auth-dialog").showModal();
    return;
  }
  const reason = prompt("Lý do báo cáo (VD: link hỏng, sai môn học, nội dung không phù hợp):");
  if (!reason || reason.trim().length < 5) return;
  const res = await fetch(`/api/resources/${resourceId}/report`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ reason: reason.trim() }),
  });
  if (res.ok) alert("Cảm ơn bạn! Báo cáo đã được gửi tới kiểm duyệt viên.");
};

window.deleteResource = async (resourceId) => {
  if (!confirm("Bạn chắc chắn muốn xóa tài liệu này?")) return;
  const res = await fetch(`/api/resources/${resourceId}`, {
    method: "DELETE",
    headers: authHeaders(),
  });
  if (res.ok) {
    await loadMeta();
    await loadResources();
    await loadStats();
  }
};

async function loadModQueue() {
  const res = await fetch("/api/moderation/reports", { headers: authHeaders() });
  if (!res.ok) return;
  const reports = await res.json();
  const list = el("mod-list");
  if (reports.length === 0) {
    list.innerHTML = "<p>Không có báo cáo nào đang chờ xử lý.</p>";
    return;
  }
  list.innerHTML = reports
    .map(
      (r) => `
      <div class="mod-item">
        <strong>${escapeHtml(r.resource_title)}</strong>
        <small>Lý do: ${escapeHtml(r.reason)} — Người báo cáo: ${escapeHtml(r.reporter_name)}</small>
        <div style="display:flex; gap:8px; margin-top:4px;">
          <button class="btn btn-outline" onclick="resolveReport(${r.id}, 'hide')">Ẩn tài liệu</button>
          <button class="btn btn-outline" onclick="resolveReport(${r.id}, 'dismiss_report')">Bỏ qua báo cáo</button>
        </div>
      </div>`
    )
    .join("");
}

window.resolveReport = async (reportId, action) => {
  const res = await fetch(`/api/moderation/reports/${reportId}/resolve`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify({ action }),
  });
  if (res.ok) {
    await loadModQueue();
    await loadResources();
    await loadStats();
  }
};

function setupEvents() {
  document.querySelectorAll("[data-close]").forEach((btn) => {
    btn.addEventListener("click", () => el(btn.dataset.close).close());
  });

  el("btn-open-auth").addEventListener("click", () => el("auth-dialog").showModal());
  el("btn-open-share").addEventListener("click", () => {
    if (!state.token) {
      el("auth-dialog").showModal();
      return;
    }
    el("res-edit-id").value = "";
    el("share-form").reset();
    el("share-title").textContent = "Đóng góp tài liệu miễn phí";
    el("share-submit").textContent = "Đăng tài liệu";
    el("share-error").classList.add("hidden");
    el("share-dialog").showModal();
  });
  el("btn-open-mod").addEventListener("click", async () => {
    await loadModQueue();
    el("mod-dialog").showModal();
  });
  el("btn-open-password").addEventListener("click", () => {
    el("password-form").reset();
    el("password-error").classList.add("hidden");
    el("password-dialog").showModal();
  });
  el("btn-login-to-comment").addEventListener("click", () => {
    el("detail-dialog").close();
    el("auth-dialog").showModal();
  });

  el("password-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    el("password-error").classList.add("hidden");
    const res = await fetch("/api/auth/change-password", {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({
        old_password: el("old-password").value,
        new_password: el("new-password").value,
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      el("password-error").textContent = data.detail || "Không thể đổi mật khẩu";
      el("password-error").classList.remove("hidden");
      return;
    }
    el("password-dialog").close();
    alert("Đổi mật khẩu thành công!");
  });

  el("btn-logout").addEventListener("click", () => {
    state.token = "";
    state.user = null;
    localStorage.removeItem("openstudy_token");
    localStorage.removeItem("openstudy_user");
    updateAuthUI();
    loadResources();
  });

  el("tab-login").addEventListener("click", () => {
    state.authMode = "login";
    el("tab-login").classList.add("active");
    el("tab-register").classList.remove("active");
    el("field-fullname").classList.add("hidden");
    el("auth-title").textContent = "Đăng nhập OpenStudy";
    el("auth-submit").textContent = "Đăng nhập";
  });

  el("tab-register").addEventListener("click", () => {
    state.authMode = "register";
    el("tab-register").classList.add("active");
    el("tab-login").classList.remove("active");
    el("field-fullname").classList.remove("hidden");
    el("auth-title").textContent = "Đăng ký tài khoản miễn phí";
    el("auth-submit").textContent = "Đăng ký";
  });

  el("auth-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    el("auth-error").classList.add("hidden");
    const endpoint = state.authMode === "login" ? "/api/auth/login" : "/api/auth/register";
    const body = {
      email: el("auth-email").value.trim(),
      password: el("auth-password").value,
    };
    if (state.authMode === "register") {
      body.full_name = el("auth-fullname").value.trim();
    }
    const res = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      el("auth-error").textContent = data.detail || "Thao tác thất bại";
      el("auth-error").classList.remove("hidden");
      return;
    }
    state.token = data.access_token;
    state.user = data.user;
    localStorage.setItem("openstudy_token", state.token);
    localStorage.setItem("openstudy_user", JSON.stringify(state.user));
    el("auth-dialog").close();
    updateAuthUI();
    await loadResources();
    await loadStats();
  });

  el("share-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    el("share-error").classList.add("hidden");
    const editId = el("res-edit-id").value;
    const isEdit = Boolean(editId);
    const res = await fetch(isEdit ? `/api/resources/${editId}` : "/api/resources", {
      method: isEdit ? "PATCH" : "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({
        title: el("res-title").value.trim(),
        subject: el("res-subject").value.trim(),
        grade_level: el("res-grade").value,
        resource_type: el("res-type").value,
        url: el("res-url").value.trim(),
        description: el("res-desc").value.trim(),
      }),
    });
    const data = await res.json();
    if (!res.ok) {
      el("share-error").textContent = data.detail || "Không thể lưu tài liệu";
      el("share-error").classList.remove("hidden");
      return;
    }
    el("share-form").reset();
    el("share-dialog").close();
    if (!isEdit) state.offset = 0;
    await loadMeta();
    await loadResources();
    await loadStats();
  });

  el("comment-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    if (!state.token) {
      el("auth-dialog").showModal();
      return;
    }
    if (!state.activeResourceId) return;
    const content = el("comment-input").value.trim();
    const res = await fetch(`/api/resources/${state.activeResourceId}/comments`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders() },
      body: JSON.stringify({ content }),
    });
    if (res.ok) {
      el("comment-input").value = "";
      await loadComments(state.activeResourceId);
      await loadStats();
    }
  });

  el("btn-search").addEventListener("click", () => {
    state.offset = 0;
    loadResources();
  });
  el("search-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      state.offset = 0;
      loadResources();
    }
  });
  ["filter-subject", "filter-grade", "filter-type", "filter-sort", "filter-mine"].forEach((id) => {
    el(id).addEventListener("change", () => {
      state.offset = 0;
      loadResources();
    });
  });

  el("btn-prev").addEventListener("click", () => {
    state.offset = Math.max(0, state.offset - PAGE_SIZE);
    loadResources();
  });
  el("btn-next").addEventListener("click", () => {
    state.offset += PAGE_SIZE;
    loadResources();
  });
}

updateAuthUI();
setupEvents();
Promise.all([loadStats(), loadMeta()]).then(loadResources);
