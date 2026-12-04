const searchInput = document.getElementById("studentSearch");

if (searchInput) {
    searchInput.addEventListener("input", function () {
        const searchValue = this.value.toLowerCase();
        const targetTable = document.getElementById("studentExamTable") || document;
        const rows = targetTable.querySelectorAll("tbody tr");

        rows.forEach(function (row) {
            const rowText = row.textContent.toLowerCase();
            row.style.display = rowText.includes(searchValue) ? "" : "none";
        });
    });
}

const examSearchInput = document.getElementById("examSearch");

if (examSearchInput) {
    examSearchInput.addEventListener("input", function () {
        const searchValue = this.value.toLowerCase();
        const examTable = document.getElementById("examTable");
        if (!examTable) return;

        const rows = examTable.querySelectorAll("tbody tr");
        rows.forEach(function (row) {
            const rowText = row.textContent.toLowerCase();
            row.style.display = rowText.includes(searchValue) ? "" : "none";
        });
    });
}

const addSubjectButton = document.getElementById("addSubject");
const subjectContainer = document.getElementById("subjectContainer");

if (addSubjectButton && subjectContainer) {
    addSubjectButton.addEventListener("click", function () {
        const newRow = document.createElement("div");
        newRow.className = "subject-row";

        newRow.innerHTML = `
            <input type="text" name="subject[]" placeholder="Subject name" required>
            <input type="number" name="marks[]" placeholder="Marks (0–100)" min="0" max="100" required>
            <input type="number" name="held[]" placeholder="Classes held" min="0" required>
            <input type="number" name="attended[]" placeholder="Classes attended" min="0" required>
            <button type="button" class="remove-button" onclick="removeSubject(this)">×</button>
        `;

        subjectContainer.appendChild(newRow);
    });
}

function removeSubject(button) {
    const rows = document.querySelectorAll(".subject-row");

    if (rows.length > 1) {
        button.parentElement.remove();
    }
}

/* =========================================
   LIVE 3D PERFORMANCE TRACKER LOGIC
========================================= */
let activeTrackerFilter = "all";

function getFilteredTrackerData() {
    const raw = Array.isArray(window.EDUTRACK_LIVE_DATA) ? window.EDUTRACK_LIVE_DATA : [];
    if (activeTrackerFilter === "defaulters") {
        return raw.filter((s) => Number(s.attendance) < 75);
    }
    if (activeTrackerFilter === "top") {
        return [...raw]
            .sort((a, b) => Number(b.average_marks) - Number(a.average_marks))
            .slice(0, 5);
    }
    return raw;
}

function inspectStudentBar(student) {
    const inspector = document.getElementById("trackerInspector");
    if (!inspector || !student) return;

    const attStatus = Number(student.attendance) < 75 ? "⚠️ Below 75% Threshold" : "✅ Attendance OK";
    inspector.innerHTML = `
        <strong>${student.name}</strong> (ID: <code>${student.student_id}</code> · ${student.department || "CSE"} Sem ${student.semester || "1"}) —
        <strong>Average Marks:</strong> ${Number(student.average_marks).toFixed(1)} &nbsp;|&nbsp;
        <strong>Attendance:</strong> ${Number(student.attendance).toFixed(1)}% (${student.attended}/${student.held} classes) &nbsp;|&nbsp;
        <span>${attStatus}</span>
    `;
}

function render3DTracker() {
    const barsRow = document.getElementById("bars3dRow");
    if (!barsRow) return;

    const data = getFilteredTrackerData();
    barsRow.innerHTML = "";

    if (!data.length) {
        barsRow.innerHTML = `<p style="color:#94a3b8;font-size:13px;padding:24px;">No student records match this filter.</p>`;
        return;
    }

    const maxScale = 115;
    const maxPx = 210;

    data.forEach((student) => {
        const marksVal = Math.max(0, Math.min(100, Number(student.average_marks) || 0));
        const attVal = Math.max(0, Math.min(100, Number(student.attendance) || 0));

        const marksHeight = Math.max(8, Math.round((marksVal / maxScale) * maxPx));
        const attHeight = Math.max(8, Math.round((attVal / maxScale) * maxPx));
        const isLowAtt = attVal < 75;

        const group = document.createElement("div");
        group.className = "student-3d-group";
        group.addEventListener("mouseenter", () => inspectStudentBar(student));
        group.addEventListener("click", () => inspectStudentBar(student));

        group.innerHTML = `
            <div class="twin-bars-3d">
                <div class="bar-3d-col marks-col" style="height: ${marksHeight}px;" title="Average Marks: ${marksVal}">
                    <span class="bar-val-3d">${marksVal.toFixed(1)}</span>
                </div>
                <div class="bar-3d-col att-col ${isLowAtt ? "low-att" : ""}" style="height: ${attHeight}px;" title="Attendance: ${attVal}%">
                    <span class="bar-val-3d">${attVal.toFixed(1)}%</span>
                </div>
            </div>
            <div class="student-3d-label">
                ${student.name}
                <small>ID: ${student.student_id}</small>
            </div>
        `;

        barsRow.appendChild(group);
    });

    inspectStudentBar(data[0]);
}

function setTrackerFilter(filterName, btnEl) {
    activeTrackerFilter = filterName;
    document.querySelectorAll("[data-tracker-filter]").forEach((btn) => {
        btn.classList.toggle("active", btn.dataset.trackerFilter === filterName);
    });
    render3DTracker();
}

function toggleMatplotlibView() {
    const box = document.getElementById("matplotlibGraphBox");
    if (!box) return;
    box.style.display = box.style.display === "none" ? "block" : "none";
}

function init3DTiltStage() {
    const viewport = document.getElementById("stage3dViewport");
    const inner = document.getElementById("stage3dInner");
    if (!viewport || !inner) return;

    viewport.addEventListener("mousemove", (e) => {
        const rect = viewport.getBoundingClientRect();
        const nx = ((e.clientX - rect.left) / rect.width - 0.5) * 2;
        const ny = ((e.clientY - rect.top) / rect.height - 0.5) * 2;
        const rotateY = nx * 8;
        const rotateX = 6 - ny * 6;
        inner.style.transform = `rotateX(${rotateX.toFixed(2)}deg) rotateY(${rotateY.toFixed(2)}deg)`;
    });

    viewport.addEventListener("mouseleave", () => {
        inner.style.transform = "rotateX(6deg) rotateY(0deg)";
    });
}

render3DTracker();
init3DTiltStage();