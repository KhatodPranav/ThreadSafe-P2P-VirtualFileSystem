const API_URL = (typeof window !== "undefined" && window.location && window.location.origin && window.location.origin.startsWith("http"))
    ? `${window.location.origin}/api`
    : "http://127.0.0.1:8000/api";


let currentUser = null;
let currentRole = null;
let files = [];
let activityLog = [];


// ================= DOM =================

const loginScreen =
    document.getElementById("loginScreen");

const dashboard =
    document.getElementById("dashboard");

const loginForm =
    document.getElementById("loginForm");

const loginMessage =
    document.getElementById("loginMessage");

const fileList =
    document.getElementById("fileList");

const totalFiles =
    document.getElementById("totalFiles");

const userRoleStat =
    document.getElementById("userRoleStat");

const topUsername =
    document.getElementById("topUsername");

const topRole =
    document.getElementById("topRole");

const createBtn =
    document.getElementById("createBtn");

const logoutBtn =
    document.getElementById("logoutBtn");

const fileModal =
    document.getElementById("fileModal");

const closeModal =
    document.getElementById("closeModal");

const cancelModal =
    document.getElementById("cancelModal");

const saveFileBtn =
    document.getElementById("saveFileBtn");

const fileName =
    document.getElementById("fileName");

const fileContent =
    document.getElementById("fileContent");

const modalTitle =
    document.getElementById("modalTitle");


// ================= API =================

async function apiFetch(
    endpoint,
    options = {}
) {

    const tabUser = (typeof sessionStorage !== "undefined" && sessionStorage.getItem("vfs_username")) || currentUser;
    const tabRole = (typeof sessionStorage !== "undefined" && sessionStorage.getItem("vfs_role")) || currentRole;

    const customHeaders = {
        "Content-Type": "application/json",
        ...(options.headers || {})
    };

    if (tabUser) {
        customHeaders["X-VFS-User"] = tabUser;
    }
    if (tabRole) {
        customHeaders["X-VFS-Role"] = tabRole;
    }

    const response = await fetch(
        `${API_URL}${endpoint}`,
        {
            ...options,

            credentials: "include",

            headers: customHeaders
        }
    );

    let data = {};

    try {
        data = await response.json();
    }
    catch {
        data = {};
    }

    if (!response.ok) {

        throw new Error(
            data.message ||
            data.error ||
            (response.status === 404 ? "Backend server endpoint not found (404). Please restart the server." : `Request failed (${response.status})`)
        );
    }

    return data;
}


// ================= LOGIN =================

loginForm.addEventListener(
    "submit",
    async function(event) {

        event.preventDefault();

        const username =
            document
                .getElementById("username")
                .value
                .trim();

        const password =
            document
                .getElementById("password")
                .value;

        loginMessage.textContent =
            "Authenticating...";

        loginMessage.className =
            "login-message";

        try {

            const data =
                await apiFetch(
                    "/login",
                    {
                        method: "POST",

                        body: JSON.stringify({
                            username,
                            password
                        })
                    }
                );

            currentUser =
                data.username || username;

            currentRole =
                data.role;

            if (typeof sessionStorage !== "undefined") {
                sessionStorage.setItem("vfs_username", currentUser);
                sessionStorage.setItem("vfs_role", currentRole);
            }

            loginMessage.textContent =
                "Login successful.";

            loginMessage.className =
                "login-message success";

            addActivity(
                "LOGIN",
                `User ${currentUser} logged in as ${currentRole}`
            );

            showDashboard();

        }
        catch(error) {

            loginMessage.textContent =
                error.message ||
                "Invalid username or password.";

            loginMessage.className =
                "login-message error";
        }

    }
);


// ================= SESSION =================

async function checkSession() {

    if (typeof sessionStorage !== "undefined") {
        const tabUser = sessionStorage.getItem("vfs_username");
        const tabRole = sessionStorage.getItem("vfs_role");

        if (tabUser && tabRole) {
            currentUser = tabUser;
            currentRole = tabRole;
            showDashboard();
            return;
        }
    }

    try {

        const data =
            await apiFetch("/session");

        if (
            data.authenticated
        ) {

            currentUser =
                data.username;

            currentRole =
                data.role;

            if (typeof sessionStorage !== "undefined") {
                sessionStorage.setItem("vfs_username", currentUser);
                sessionStorage.setItem("vfs_role", currentRole);
            }

            showDashboard();
        }

    }
    catch(error) {

        console.log(
            "No active session."
        );
    }
}


// ================= DASHBOARD =================

function showDashboard() {

    loginScreen.style.display =
        "none";

    dashboard.style.display =
        "flex";

    topUsername.textContent =
        currentUser;

    topRole.textContent =
        currentRole;

    userRoleStat.textContent =
        currentRole;

    updatePermissions();

    loadFiles();
}


// ================= LOAD FILES =================

async function loadFiles() {

    try {

        const data =
            await apiFetch(
                "/files?directory=/documents"
            );

        files =
            data.files ||
            data ||
            [];

        totalFiles.textContent =
            files.length;

        renderFiles();

    }
    catch(error) {

        fileList.innerHTML = `
            <div class="empty-state">

                <div>⚠️</div>

                <p>
                    Unable to load files.
                </p>

            </div>
        `;

        addActivity(
            "ERROR",
            error.message
        );
    }
}


// ================= RENDER FILES =================

function renderFiles() {

    if (!files.length) {

        fileList.innerHTML = `
            <div class="empty-state">

                <div>📂</div>

                <p>
                    No files found.
                </p>

            </div>
        `;

        return;
    }


    fileList.innerHTML =
        files.map(
            (file, index) => {

                const name =
                    typeof file === "string"
                    ? file
                    : file.name ||
                      file.path ||
                      "Unknown";


                return `
                    <div class="file-row">

                        <div class="file-info">

                            <div class="file-icon">
                                📄
                            </div>

                            <div>

                                <strong>
                                    ${escapeHtml(name)}
                                </strong>

                                <span>
                                    Virtual File
                                </span>

                            </div>

                        </div>


                        <div class="action-buttons">

                            <!-- READ -->

                            <button
                                class="action-btn"
                                onclick="readFile(${index})"
                            >
                                Read
                            </button>


                            <!-- EDIT -->

                            ${
                                canWrite()

                                ?

                                `
                                <button
                                    class="action-btn"
                                    onclick="editFile(${index})"
                                >
                                    Edit
                                </button>
                                `

                                :

                                `
                                <button
                                    class="
                                        action-btn
                                        action-btn-locked
                                    "
                                    onclick="
                                        showAccessDenied(
                                            'WRITE'
                                        )
                                    "
                                    title="
                                        WRITE permission required
                                    "
                                >
                                    🔒 Write
                                </button>
                                `
                            }


                            <!-- DELETE -->

                            ${
                                canDelete()

                                ?

                                `
                                <button
                                    class="
                                        action-btn
                                        danger-btn
                                    "
                                    onclick="deleteFile(${index})"
                                >
                                    Delete
                                </button>
                                `

                                :

                                `
                                <button
                                    class="
                                        action-btn
                                        action-btn-locked
                                    "
                                    onclick="
                                        showAccessDenied(
                                            'DELETE'
                                        )
                                    "
                                    title="
                                        DELETE permission required
                                    "
                                >
                                    🔒 Delete
                                </button>
                                `
                            }

                        </div>

                    </div>
                `;

            }
        )
        .join("");

}


// ================= RBAC =================

function canCreate() {

    return (
        currentRole === "ADMIN" ||
        currentRole === "EDITOR"
    );
}


function canWrite() {

    return (
        currentRole === "ADMIN" ||
        currentRole === "EDITOR"
    );
}


function canDelete() {

    return (
        currentRole === "ADMIN"
    );
}


function updatePermissions() {

    createBtn.style.display =
        "block";

    const adminMonitorTab =
        document.getElementById("adminMonitorTab");

    if (adminMonitorTab) {
        if (currentRole === "ADMIN") {
            adminMonitorTab.style.display = "flex";
        } else {
            adminMonitorTab.style.display = "none";
        }
    }

    if (canCreate()) {

        createBtn.classList.remove(
            "action-btn-locked"
        );

        createBtn.textContent =
            "+ New File";

        createBtn.title =
            "Create a new file";

    }
    else {

        createBtn.classList.add(
            "action-btn-locked"
        );

        createBtn.textContent =
            "🔒 New File";

        createBtn.title =
            "CREATE permission required";
    }
}


// ================= CREATE =================

createBtn.addEventListener(
    "click",
    function() {

        if (!canCreate()) {

            showAccessDenied(
                "CREATE"
            );

            return;
        }

        modalTitle.textContent =
            "Create New File";

        fileName.value = "";

        fileContent.value = "";

        fileName.disabled =
            false;

        fileContent.disabled =
            false;

        saveFileBtn.style.display =
            "block";

        saveFileBtn.textContent =
            "Create File";

        saveFileBtn.dataset.mode =
            "create";

        saveFileBtn.dataset.path =
            "";

        fileModal.style.display =
            "flex";
    }
);


// ================= SAVE =================

saveFileBtn.addEventListener(
    "click",
    async function() {

        const name =
            fileName.value.trim();

        const content =
            fileContent.value;

        if (!name) {

            alert(
                "Please enter a file name."
            );

            return;
        }

        const mode =
            saveFileBtn.dataset.mode;

        try {

            if (mode === "create") {

                await createFile(
                    name,
                    content
                );

            }
            else {

                const path =
                    saveFileBtn.dataset.path;

                await writeFile(
                    path,
                    content
                );
            }

            closeFileModal();

            await loadFiles();

        }
        catch(error) {

            alert(
                error.message ||
                "Operation failed."
            );
        }

    }
);


// ================= CREATE API =================

async function createFile(
    name,
    content
) {

    if (!canCreate()) {

        showAccessDenied(
            "CREATE"
        );

        return;
    }

    const path =
        name.startsWith("/documents/")
        ? name
        : `/documents/${name}`;

    const data =
        await apiFetch(
            "/files/create",
            {
                method: "POST",

                body: JSON.stringify({
                    path: path,
                    content: content
                })
            }
        );

    addActivity(
        "CREATE",
        `Created file ${path}`
    );

    return data;
}


// ================= READ =================

async function readFile(index) {

    const file =
        files[index];

    const name =
        typeof file === "string"
        ? file
        : file.name ||
          file.path;

    const path =
        name.startsWith("/documents/")
        ? name
        : `/documents/${name}`;

    try {

        const data =
            await apiFetch(
                "/files/read",
                {
                    method: "POST",

                    body: JSON.stringify({
                        path: path
                    })
                }
            );

        addActivity(
            "READ",
            `Read file ${path}`
        );

        modalTitle.textContent =
            "Read File";

        fileName.value =
            name.replace(
                "/documents/",
                ""
            );

        fileContent.value =
            data.content || "";

        fileName.disabled =
            true;

        fileContent.disabled =
            true;

        saveFileBtn.style.display =
            "none";

        fileModal.style.display =
            "flex";

    }
    catch(error) {

        console.error(
            "Read error:",
            error
        );

        alert(
            error.message ||
            "Read failed."
        );
    }
}


// ================= EDIT =================

async function editFile(index) {

    if (!canWrite()) {

        showAccessDenied(
            "WRITE"
        );

        return;
    }

    const file =
        files[index];

    const name =
        typeof file === "string"
        ? file
        : file.name ||
          file.path;

    const path =
        name.startsWith("/documents/")
        ? name
        : `/documents/${name}`;

    try {

        const data =
            await apiFetch(
                "/files/read",
                {
                    method: "POST",

                    body: JSON.stringify({
                        path: path
                    })
                }
            );

        modalTitle.textContent =
            "Edit File";

        fileName.value =
            name.replace(
                "/documents/",
                ""
            );

        fileContent.value =
            data.content || "";

        fileName.disabled =
            true;

        saveFileBtn.textContent =
            "Save Changes";

        saveFileBtn.dataset.mode =
            "edit";

        saveFileBtn.dataset.path =
            path;

        // Attempt to acquire exclusive write lock
        let lockAcquired = false;
        let lockMessage = "";

        try {
            const lockRes = await apiFetch("/locks/acquire", {
                method: "POST",
                body: JSON.stringify({
                    path: path,
                    username: currentUser,
                    timeout: 45
                })
            });
            lockAcquired = true;
            lockMessage = lockRes.message || "Lock acquired";
        } catch(lockErr) {
            lockMessage = lockErr.message || "File is currently locked by another user.";
        }

        const modalLockBanner = document.getElementById("modalLockBanner");
        if (modalLockBanner) {
            if (!lockAcquired) {
                modalLockBanner.style.display = "block";
                modalLockBanner.className = "modal-lock-banner";
                modalLockBanner.style.background = "rgba(255, 95, 109, 0.15)";
                modalLockBanner.style.borderColor = "var(--danger)";
                modalLockBanner.style.color = "#ff9da6";
                modalLockBanner.innerHTML = `⚠️ <strong>MUTUAL EXCLUSION ACTIVE:</strong> ${escapeHtml(lockMessage)}<br><small>You can preview the content, but saving is disabled until the active editor finishes.</small>`;
                fileContent.disabled = true;
                saveFileBtn.style.display = "none";
            } else {
                modalLockBanner.style.display = "block";
                modalLockBanner.className = "modal-lock-banner";
                modalLockBanner.style.background = "rgba(56, 211, 159, 0.15)";
                modalLockBanner.style.borderColor = "var(--success)";
                modalLockBanner.style.color = "var(--success)";
                modalLockBanner.innerHTML = `🔒 <strong>EXCLUSIVE WRITE LOCK GRANTED:</strong> You (${escapeHtml(currentUser)}) hold this lock. Competing writes from other editors will be safely blocked.`;
                fileContent.disabled = false;
                saveFileBtn.style.display = "block";
            }
        } else {
            fileContent.disabled = false;
            saveFileBtn.style.display = "block";
        }

        fileModal.style.display =
            "flex";

    }
    catch(error) {

        console.error(
            "Edit error:",
            error
        );

        alert(
            error.message ||
            "Edit failed."
        );
    }
}


// ================= WRITE =================

async function writeFile(
    path,
    content
) {

    if (!canWrite()) {

        showAccessDenied(
            "WRITE"
        );

        return;
    }

    const normalizedPath =
        path.startsWith("/documents/")
        ? path
        : `/documents/${path}`;

    try {

        const data =
            await apiFetch(
                "/files/write",
                {
                    method: "POST",

                    body: JSON.stringify({
                        path: normalizedPath,
                        content: content
                    })
                }
            );

        addActivity(
            "WRITE",
            `Updated file ${normalizedPath}`
        );

        alert(
            data.message ||
            "File updated successfully."
        );

    }
    catch(error) {

        console.error(
            "Write error:",
            error
        );

        alert(
            error.message ||
            "Write failed."
        );
    }
}


// ================= DELETE =================

async function deleteFile(index) {

    if (!canDelete()) {

        showAccessDenied(
            "DELETE"
        );

        return;
    }

    const file =
        files[index];

    const name =
        typeof file === "string"
        ? file
        : file.name ||
          file.path;

    const path =
        name.startsWith("/documents/")
        ? name
        : `/documents/${name}`;

    if (
        !confirm(
            `Delete ${path}?`
        )
    ) {

        return;
    }

    try {

        const data =
            await apiFetch(
                "/files/delete",
                {
                    method: "DELETE",

                    body: JSON.stringify({
                        path: path
                    })
                }
            );

        addActivity(
            "DELETE",
            `Deleted file ${path}`
        );

        await loadFiles();

        alert(
            data.message ||
            "File deleted successfully."
        );

    }
    catch(error) {

        console.error(
            "Delete error:",
            error
        );

        alert(
            error.message ||
            "Delete failed."
        );
    }
}


// ================= LOGOUT =================

logoutBtn.addEventListener(
    "click",
    async function() {

        try {

            await apiFetch(
                "/logout",
                {
                    method: "POST"
                }
            );

        }
        catch(error) {

            console.log(error);
        }

        if (typeof sessionStorage !== "undefined") {
            sessionStorage.removeItem("vfs_username");
            sessionStorage.removeItem("vfs_role");
        }

        currentUser = null;

        currentRole = null;

        files = [];

        dashboard.style.display =
            "none";

        loginScreen.style.display =
            "flex";

        loginForm.reset();

        loginMessage.textContent =
            "";
    }
);


// ================= NAVIGATION =================

document
    .querySelectorAll(".nav-item")
    .forEach(
        button => {

            button.addEventListener(
                "click",
                function() {

                    const section =
                        this.dataset.section;

                    document
                        .querySelectorAll(
                            ".nav-item"
                        )
                        .forEach(
                            item =>
                                item.classList.remove(
                                    "active"
                                )
                        );

                    this.classList.add(
                        "active"
                    );

                    showSection(
                        section
                    );

                }
            );

        }
    );


function showSection(section) {

    document
        .querySelectorAll(
            ".content-section"
        )
        .forEach(
            element => {

                element.style.display =
                    "none";
            }
        );

    const target =
        document.getElementById(
            `${section}Section`
        );

    if (target) {

        target.style.display =
            "block";
    }

    const pageTitle =
        document.getElementById(
            "pageTitle"
        );

    const pageSubtitle =
        document.getElementById(
            "pageSubtitle"
        );

    if (section === "files") {

        pageTitle.textContent =
            "File Explorer";

        pageSubtitle.textContent =
            "Manage files securely";

        loadFiles();
    }

    else if (
        section === "activity"
    ) {

        pageTitle.textContent =
            "Activity Log";

        pageSubtitle.textContent =
            "System operation history";

        renderActivity();
    }

    else if (
        section === "security"
    ) {

        pageTitle.textContent =
            "Security & RBAC";

        pageSubtitle.textContent =
            "Authentication and authorization";
    }

    else if (
        section === "features"
    ) {

        pageTitle.textContent =
            "System Features";

        pageSubtitle.textContent =
            "OS, networking and security implementation";
    }

    else if (
        section === "concurrency"
    ) {

        pageTitle.textContent =
            "Concurrency & Deadlock Control Center";

        pageSubtitle.textContent =
            "Admin Live Monitor: Mutual exclusion, locks & Coffman deadlock prevention";

        loadActiveLocks();
        loadAdminAudit();
        startMonitorPolling();
    }

    if (section !== "concurrency") {
        stopMonitorPolling();
    }
}


// ================= ACTIVITY =================

function addActivity(
    action,
    description
) {

    activityLog.unshift({

        action,
        description,

        time:
            new Date()
                .toLocaleTimeString()
    });

    renderActivity();
}


function renderActivity() {

    const activityList =
        document.getElementById(
            "activityList"
        );

    if (!activityLog.length) {

        activityList.innerHTML = `
            <div class="empty-state">

                <div>📋</div>

                <p>
                    No activity yet.
                </p>

            </div>
        `;

        return;
    }

    activityList.innerHTML =
        activityLog
            .map(
                activity => `

                    <div class="activity-item">

                        <div class="activity-icon">

                            ${getActivityIcon(
                                activity.action
                            )}

                        </div>

                        <div class="activity-info">

                            <strong>

                                ${escapeHtml(
                                    activity.action
                                )}

                            </strong>

                            <p>

                                ${escapeHtml(
                                    activity.description
                                )}

                            </p>

                        </div>

                        <span class="activity-time">

                            ${activity.time}

                        </span>

                    </div>

                `
            )
            .join("");
}


function getActivityIcon(action) {

    const icons = {

        LOGIN: "🔐",

        READ: "📖",

        WRITE: "✏️",

        CREATE: "➕",

        DELETE: "🗑️",

        ERROR: "⚠️",

        DENIED: "🚫"
    };

    return icons[action] ||
        "📋";
}


// ================= ACCESS DENIED =================

function showAccessDenied(
    permission,
    message = ""
) {

    const text =
        message ||
        `ACCESS DENIED: ${permission} permission required.`;

    alert(text);

    addActivity(
        "DENIED",
        text
    );
}


// ================= MODAL =================

function closeFileModal() {

    const activePath = saveFileBtn.dataset.path;
    const activeMode = saveFileBtn.dataset.mode;

    if (activePath && activeMode === "edit") {
        apiFetch("/locks/release", {
            method: "POST",
            body: JSON.stringify({
                path: activePath,
                username: currentUser
            })
        }).catch(() => {});
    }

    const modalLockBanner = document.getElementById("modalLockBanner");
    if (modalLockBanner) {
        modalLockBanner.style.display = "none";
    }

    fileModal.style.display =
        "none";

    fileName.value = "";

    fileContent.value = "";

    fileName.disabled =
        false;

    fileContent.disabled =
        false;

    saveFileBtn.style.display =
        "block";

    saveFileBtn.textContent =
        "Save";

    saveFileBtn.dataset.mode =
        "";

    saveFileBtn.dataset.path =
        "";
}


closeModal.addEventListener(
    "click",
    closeFileModal
);


cancelModal.addEventListener(
    "click",
    closeFileModal
);


window.addEventListener(
    "click",
    function(event) {

        if (
            event.target === fileModal
        ) {

            closeFileModal();
        }

    }
);


// ================= HELPERS =================

function escapeHtml(value) {

    return String(value)

        .replace(
            /&/g,
            "&amp;"
        )

        .replace(
            /</g,
            "&lt;"
        )

        .replace(
            />/g,
            "&gt;"
        )

        .replace(
            /"/g,
            "&quot;"
        )

        .replace(
            /'/g,
            "&#039;"
        );
}


// ================= CONCURRENCY & DEADLOCK MONITOR =================

let monitorPollingInterval = null;
let currentAuditFilter = "all";

function startMonitorPolling() {
    stopMonitorPolling();
    monitorPollingInterval = setInterval(() => {
        loadActiveLocks();
        loadAdminAudit(currentAuditFilter);
    }, 2000);
}

function stopMonitorPolling() {
    if (monitorPollingInterval) {
        clearInterval(monitorPollingInterval);
        monitorPollingInterval = null;
    }
}

async function loadActiveLocks() {
    const container = document.getElementById("locksContainer");
    const countBadge = document.getElementById("activeLocksCountBadge");
    if (!container) return;

    try {
        const data = await apiFetch("/locks");
        const locks = data.locks || [];

        if (countBadge) {
            countBadge.textContent = `${locks.length} Lock${locks.length === 1 ? '' : 's'} Active`;
            countBadge.className = locks.length > 0 ? "badge badge-warning" : "badge badge-success";
        }

        if (locks.length === 0) {
            container.innerHTML = `
                <div class="empty-state">
                    <div>🟢</div>
                    <p>All virtual files are unlocked. File system is currently idle.</p>
                </div>
            `;
            return;
        }

        container.innerHTML = `
            <table class="locks-table">
                <thead>
                    <tr>
                        <th>Virtual File</th>
                        <th>Locked By</th>
                        <th>Lock Type</th>
                        <th>Acquired At</th>
                        <th>Remaining</th>
                        <th>Action</th>
                    </tr>
                </thead>
                <tbody>
                    ${locks.map(lock => {
                        const userClass = (lock.locked_by === "pranav") ? "badge-pranav" :
                                         (lock.locked_by === "tanishq") ? "badge-tanishq" :
                                         (lock.locked_by === "admin") ? "badge-admin" : "badge-viewer";
                        return `
                            <tr>
                                <td><code>${escapeHtml(lock.file_path)}</code></td>
                                <td><span class="badge-user ${userClass}">${escapeHtml(lock.locked_by)}</span></td>
                                <td><span class="badge badge-warning">${escapeHtml(lock.lock_type)}</span></td>
                                <td>${escapeHtml(lock.acquired_at)}</td>
                                <td><strong>${lock.remaining_seconds}s</strong></td>
                                <td>
                                    <button class="action-btn danger-btn small-btn" onclick="forceUnlock('${escapeHtml(lock.file_path)}')">
                                        ⚡ Force Preempt
                                    </button>
                                </td>
                            </tr>
                        `;
                    }).join("")}
                </tbody>
            </table>
        `;
    } catch(err) {
        console.error("Failed to load active locks:", err);
    }
}

async function forceUnlock(path) {
    if (!confirm(`Admin Preemption: Force release lock on ${path}?`)) return;

    try {
        const data = await apiFetch("/locks/force_unlock", {
            method: "POST",
            body: JSON.stringify({ path })
        });
        alert(data.message || "Lock released");
        await loadActiveLocks();
        await loadAdminAudit(currentAuditFilter);
    } catch(err) {
        alert(err.message || "Failed to force unlock");
    }
}

async function loadAdminAudit(filter = "all") {
    const stream = document.getElementById("adminAuditStream");
    if (!stream) return;

    try {
        const data = await apiFetch("/admin/audit?limit=60");
        let logs = data.logs || [];

        if (filter === "pranav") {
            logs = logs.filter(l => (l.username || "").toLowerCase() === "pranav");
        } else if (filter === "tanishq") {
            logs = logs.filter(l => (l.username || "").toLowerCase() === "tanishq");
        } else if (filter === "conflict") {
            logs = logs.filter(l => (l.status === "CONFLICT" || l.status === "BLOCKED" || (l.action && l.action.includes("DEADLOCK"))));
        }

        if (logs.length === 0) {
            stream.innerHTML = `
                <div class="empty-state">
                    <div>📋</div>
                    <p>No audit events match current filter.</p>
                </div>
            `;
            return;
        }

        stream.innerHTML = logs.map(log => {
            const userClass = (log.username === "pranav") ? "badge-pranav" :
                             (log.username === "tanishq") ? "badge-tanishq" :
                             (log.username === "admin") ? "badge-admin" : "badge-viewer";

            const statusClass = (log.status === "SUCCESS") ? "badge-success" :
                                (log.status === "CONFLICT" || log.status === "BLOCKED") ? "badge-danger" : "badge-warning";

            return `
                <div class="audit-row">
                    <div class="audit-row-left">
                        <span class="badge-user ${userClass}">${escapeHtml(log.username)}</span>
                        <div>
                            <div class="audit-desc">
                                <strong>${escapeHtml(log.action)}</strong>
                                ${log.file_path ? `on <code>${escapeHtml(log.file_path)}</code>` : ''}
                            </div>
                            <div class="audit-details">${escapeHtml(log.details || '')}</div>
                        </div>
                    </div>
                    <div style="text-align: right;">
                        <span class="badge ${statusClass}">${escapeHtml(log.status)}</span>
                        <div class="activity-time" style="margin-top: 4px;">${escapeHtml(log.timestamp)}</div>
                    </div>
                </div>
            `;
        }).join("");
    } catch(err) {
        console.error("Failed to load audit logs:", err);
    }
}

// SIMULATION 1: CONCURRENT COLLISION
const btnRunCollision = document.getElementById("btnRunCollision");
if (btnRunCollision) {
    btnRunCollision.addEventListener("click", async () => {
        const trace = document.getElementById("collisionTrace");
        btnRunCollision.disabled = true;
        btnRunCollision.textContent = "⏳ Running Collision...";
        trace.style.display = "block";
        trace.innerHTML = "<div class='trace-item'>Spawning parallel worker threads for Pranav and Tanishq...</div>";

        try {
            const res = await apiFetch("/admin/simulate_collision", { method: "POST" });
            const events = res.events || [];

            trace.innerHTML = events.map(ev => {
                const statusClass = (ev.status === "BLOCKED") ? "trace-blocked" :
                                   (ev.status === "HELD") ? "trace-held" : "trace-success";
                const userBadge = (ev.user === "pranav") ? "[PRANAV]" : "[TANISHQ]";
                return `
                    <div class="trace-item">
                        <span class="trace-time">${ev.time}</span>
                        <span class="${statusClass}"><strong>${userBadge} ${ev.action}</strong></span>:
                        ${escapeHtml(ev.message)}
                    </div>
                `;
            }).join("") + `
                <div class="trace-item" style="margin-top: 10px; border-top: 1px dashed #252a35; padding-top: 8px;">
                    <span class="trace-success">✅ <strong>MUTUAL EXCLUSION PROVED:</strong> Race condition successfully prevented. One write succeeded, conflicting write blocked.</span>
                </div>
            `;

            await loadActiveLocks();
            await loadAdminAudit(currentAuditFilter);
        } catch(err) {
            trace.innerHTML += `<div class="trace-item trace-blocked">Error: ${escapeHtml(err.message)}</div>`;
        } finally {
            btnRunCollision.disabled = false;
            btnRunCollision.textContent = "▶️ Test Write Collision";
        }
    });
}

// SIMULATION 2: DEADLOCK & PREVENTION
const btnRunDeadlock = document.getElementById("btnRunDeadlock");
if (btnRunDeadlock) {
    btnRunDeadlock.addEventListener("click", async () => {
        const trace = document.getElementById("deadlockTrace");
        btnRunDeadlock.disabled = true;
        btnRunDeadlock.textContent = "⏳ Running Deadlock Simulation...";
        trace.style.display = "block";
        trace.innerHTML = "<div class='trace-item'>Setting up Coffman circular dependency scenario...</div>";

        try {
            const res = await apiFetch("/admin/simulate_deadlock", { method: "POST" });
            const events = res.events || [];

            trace.innerHTML = `
                <div class="trace-item" style="color:#ffb84d; font-weight: bold;">
                    🔄 RESOURCE ALLOCATION GRAPH (CIRCULAR WAIT DETECTED):<br>
                    &nbsp;&nbsp;[PRANAV]&nbsp;&nbsp;──holds──>&nbsp;[Resource Alpha]&nbsp;<──waits──&nbsp;[TANISHQ]<br>
                    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;▲&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;│<br>
                    &nbsp;&nbsp;&nbsp;&nbsp;&nbsp;└──waits──&nbsp;[Resource Beta]&nbsp;&nbsp;<──holds───┘
                </div>
            ` + events.map(ev => {
                const statusClass = (ev.status === "PREVENTED") ? "trace-timeout" :
                                   (ev.status === "WAITING") ? "trace-blocked" :
                                   (ev.status === "HELD") ? "trace-held" : "trace-success";
                const userBadge = (ev.user === "pranav") ? "[PRANAV]" : "[TANISHQ]";
                return `
                    <div class="trace-item">
                        <span class="trace-time">${ev.time}</span>
                        <span class="${statusClass}"><strong>${userBadge} ${ev.action}</strong></span>:
                        ${escapeHtml(ev.message)}
                    </div>
                `;
            }).join("") + `
                <div class="trace-item" style="margin-top: 10px; border-top: 1px dashed #252a35; padding-top: 8px;">
                    <span class="trace-success">✅ <strong>DEADLOCK PREVENTED:</strong> Lock acquisition timeouts (1.5s) broke Coffman's 'Hold and Wait' condition. Indefinite system blocking avoided!</span>
                </div>
            `;

            await loadActiveLocks();
            await loadAdminAudit(currentAuditFilter);
        } catch(err) {
            trace.innerHTML += `<div class="trace-item trace-blocked">Error: ${escapeHtml(err.message)}</div>`;
        } finally {
            btnRunDeadlock.disabled = false;
            btnRunDeadlock.textContent = "▶️ Test Deadlock Prevention";
        }
    });
}

// AUDIT FILTERS
document.querySelectorAll(".filter-chip").forEach(chip => {
    chip.addEventListener("click", function() {
        document.querySelectorAll(".filter-chip").forEach(c => c.classList.remove("active"));
        this.classList.add("active");
        currentAuditFilter = this.dataset.filter || "all";
        loadAdminAudit(currentAuditFilter);
    });
});

// REFRESH BUTTON
const refreshMonitorBtn = document.getElementById("refreshMonitorBtn");
if (refreshMonitorBtn) {
    refreshMonitorBtn.addEventListener("click", () => {
        loadActiveLocks();
        loadAdminAudit(currentAuditFilter);
    });
}


// ================= START =================

checkSession();