"use strict";

const items = [...(window.MOOC_MATERIALS || []), ...(window.MOOC_PREVIEWS || [])];
const byId = (id) => document.getElementById(id);
const category = byId("category");
const lesson = byId("lesson");
const video = byId("video");
const embedded = byId("embedded");
const form = byId("questions");

function renderLesson() {
  const entry = items[Number(lesson.value)];
  byId("title").textContent = entry.title;
  byId("provenance").textContent = [entry.school, entry.course, entry.duration || entry.label].filter(Boolean).join(" · ");
  const download = byId("download");
  const online = byId("online");
  video.pause();
  video.hidden = download.hidden = !entry.video;
  if (entry.video) {
    video.src = download.href = entry.video;
  } else {
    video.removeAttribute("src");
  }
  video.load();
  embedded.hidden = !entry.embed;
  if (entry.embed) {
    embedded.src = entry.embed;
  } else {
    embedded.removeAttribute("src");
  }
  online.hidden = !entry.url;
  if (entry.url) online.href = entry.url;
  byId("question-count").textContent = entry.preview
    ? `${entry.questions.length} 道待核对原题，仅供预览。`
    : `共 ${entry.questions.length} 道原题`;
  form.replaceChildren();
  entry.questions.forEach((question, i) => {
    const field = document.createElement("fieldset");
    const legend = document.createElement("legend");
    legend.textContent = `${i + 1}. ${question.stem}`;
    field.append(legend);
    for (const [code, answer] of Object.entries(question.options)) {
      const label = document.createElement("label");
      const radio = document.createElement("input");
      radio.type = "radio";
      radio.name = `question-${i}`;
      radio.value = code;
      label.append(radio, document.createTextNode(`${code}. ${answer}`));
      field.append(label);
    }
    form.append(field);
  });
  const submit = document.createElement("button");
  submit.textContent = "提交作答";
  submit.type = "submit";
  form.append(submit);
  form.onsubmit = (event) => {
    event.preventDefault();
    const answers = Object.fromEntries(new FormData(form));
    const mime = {type: "application/json;charset=utf-8"};
    const file = new Blob([JSON.stringify({video: entry.id, answers}, null, 2)], mime);
    const link = document.createElement("a");
    link.href = URL.createObjectURL(file);
    link.download = `${entry.id}-作答.json`;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  };
}

function filter() {
  lesson.replaceChildren();
  items.forEach((entry, index) => {
    if (!category.value || entry.category === category.value) {
      lesson.add(new Option(entry.title, String(index)));
    }
  });
  renderLesson();
}

if (items.length) {
  for (const label of new Set(items.map((entry) => entry.category))) {
    category.add(new Option(label, label));
  }
  const previewCount = items.filter((entry) => entry.preview).length;
  byId("status").textContent = previewCount
    ? `${previewCount} 段在线候选，可按课程类型筛选。`
    : `共 ${items.length} 段已入库视频`;
  byId("library").hidden = false;
  category.addEventListener("change", filter);
  lesson.addEventListener("change", renderLesson);
  filter();
} else {
  byId("status").textContent = "暂无通过核验的原视频与配套题目。";
}
