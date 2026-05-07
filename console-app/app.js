let timer;
let jobs = [];
let selectedJobIndex = 0;

const fallbackProducts = [
  {
    name: "LED灯",
    path: "product/LED灯",
    fileCount: 8,
    scriptPath: "/integrated_runs/solar_led_ground_light_integrated/script/00_script_plan.json",
  },
  {
    name: "T8奶茶",
    path: "product/T8奶茶",
    fileCount: 0,
    scriptPath: "/integrated_runs/t8_jasmine_integrated/script/00_script_plan.json",
  },
];

function parseScript(job) {
  try {
    return JSON.parse(job.scriptText || "{}");
  } catch {
    return { product_id: job.name, title: job.name, language: "", target_audience: "", core_promise: "", shots: [] };
  }
}

function scriptToJsonFromForm() {
  const editor = document.querySelector("#script-editor");
  const script = {
    product_id: editor.querySelector("[data-field='product_id']").value,
    title: editor.querySelector("[data-field='title']").value,
    language: editor.querySelector("[data-field='language']").value,
    target_audience: editor.querySelector("[data-field='target_audience']").value,
    hook_type: editor.querySelector("[data-field='hook_type']").value,
    core_promise: editor.querySelector("[data-field='core_promise']").value,
    shots: Array.from(editor.querySelectorAll(".shot-editor")).map((shotNode) => ({
      id: shotNode.dataset.shotId,
      voiceover: shotNode.querySelector("[data-shot-field='voiceover']").value,
      first_frame_prompt: shotNode.querySelector("[data-shot-field='first_frame_prompt']").value,
      video_prompt: shotNode.querySelector("[data-shot-field='video_prompt']").value,
    })),
  };
  return JSON.stringify(script, null, 2);
}

function makeJobs(products) {
  jobs = products.map((product, index) => ({
    ...product,
    value: 0,
    speed: 6 + ((index + 2) % 4) * 2,
    scriptText: "",
    originalScriptText: "",
  }));
}

async function loadProducts() {
  try {
    const response = await fetch("/console-app/product-manifest.json", { cache: "no-store" });
    if (!response.ok) throw new Error("manifest unavailable");
    makeJobs(await response.json());
  } catch {
    makeJobs(fallbackProducts);
  }
  await loadScripts();
  renderJobs();
  renderScriptTabs();
  selectScript(0);
}

async function loadScripts() {
  await Promise.all(
    jobs.map(async (job) => {
      const saved = window.localStorage.getItem(scriptStorageKey(job));
      try {
        const response = await fetch(job.scriptPath, { cache: "no-store" });
        if (!response.ok) throw new Error("script unavailable");
        const script = localizeScriptForDisplay(await response.json());
        job.originalScriptText = JSON.stringify(script, null, 2);
        job.scriptText = saved || job.originalScriptText;
      } catch {
        const emptyScript = {
          product: job.name,
          shots: [],
        };
        job.originalScriptText = JSON.stringify(emptyScript, null, 2);
        job.scriptText = saved || job.originalScriptText;
      }
    }),
  );
}

function scriptStorageKey(job) {
  return `script:${job.path}`;
}

function localizeScriptForDisplay(script) {
  const translators = {
    solar_led_ground_light_integrated: localizeSolarLedScript,
    t8_jasmine_integrated: localizeT8Script,
  };
  const translate = translators[script.product_id];
  return translate ? translate(structuredClone(script)) : script;
}

function localizeSolarLedScript(script) {
  script.title = "太阳能 LED 地埋灯 UGC 短视频";
  script.language = "英语";
  script.target_audience = "有庭院、露台、花园或户外步道的用户，希望不用布线就能获得低成本、耐候、氛围感好的夜间照明。";
  script.hook_type = "痛点开场 / 户外照明升级";
  script.core_promise = "无需布线的太阳能地埋灯，白天自动充电，天黑自动亮灯，提供柔和暖光氛围，并能适应户外风雨环境。";
  const shotText = {
    shot_01_hook: {
      first_frame_prompt: "使用产品参考图、比例参考图、角色参考图和集成参考图作为严格依据，生成第 1 个镜头首帧。同一位女主站在傍晚偏暗的庭院或花园步道旁，手持一个真实大小的太阳能 LED 地埋灯，位置在胸口附近。产品应为手掌大小，圆形银色上盖清晰可见，中央黑色太阳能板、12 颗 LED 灯珠、无电线。女主友好地看向镜头，有明确的开场吸引力，竖屏 9:16，超写实 UGC 风格。",
      video_prompt: "女主举起手掌大小的太阳能地埋灯，指向身后偏暗的步道，然后回看镜头，表情像是在说“看这个”。轻微手持 UGC 镜头感。产品形状、大小、银色外圈、黑色太阳能板、LED 灯珠和螺丝细节保持一致。时长 4 秒。",
    },
    shot_02_no_wiring_install: {
      first_frame_prompt: "使用所有上传参考图生成第 2 个镜头首帧。中近景：同一位女主蹲在花园小路旁，把太阳能地埋灯的地插插入土壤。黑色地插和圆形银色上盖都要可见，产品保持约 115mm 的手掌大小，无电线、无工具。户外白天或傍晚安装场景，竖屏 9:16，超写实。",
      video_prompt: "女主把地插压入步道旁的土壤中，然后轻拍圆形银色顶部，展示已经安装好。画面中不出现电线、不出现工具。镜头保持足够近，能看清银色外圈、黑色面板、LED 灯珠、螺丝和地插。时长 5 秒。",
    },
    shot_03_solar_auto_on: {
      first_frame_prompt: "使用所有上传参考图生成第 3 个镜头首帧。自然的昼夜转换感：太阳能地埋灯安装在草地或石板边，阳光照在黑色太阳能板上，旁边另一盏灯在黄昏开始发出暖光。产品保持低矮、圆形、银色、手掌大小。无文字覆盖，竖屏 9:16，超写实。",
      video_prompt: "呈现从日照到黄昏的柔和时间变化：安装好的太阳能地埋灯接收阳光，随后环境变暗时暖光 LED 自然亮起。产品比例和细节保持准确。时长 5 秒。",
    },
    shot_04_warm_led_ambience: {
      first_frame_prompt: "使用所有上传参考图生成第 4 个镜头首帧。傍晚低角度视角沿着花园步道拍摄，多盏太阳能 LED 地埋灯以真实间距安装。12 颗 LED 发出柔和暖光，不是刺眼聚光灯。灯具顶部能看到银色外圈和黑色中心，和石板/草地相比保持手掌大小。温馨户外氛围，竖屏 9:16，超写实。",
      video_prompt: "镜头沿着步道缓慢滑动，多盏暖光地埋灯依次形成舒适的路径照明。灯具始终是低矮圆形地埋灯，不变成高杆灯。暖光可见但不过曝。时长 5 秒。",
    },
    shot_05_weather_durable: {
      first_frame_prompt: "使用所有上传参考图生成第 5 个镜头首帧。雨后或带有水滴的近景：安装好的太阳能地埋灯上有水珠，银色拉丝不锈钢外圈和黑色太阳能板清晰可见，暖光 LED 正在发光。周围是花园土壤或石板，表现户外耐用感，无损坏、无电线。竖屏 9:16，超写实微距产品细节。",
      video_prompt: "水珠停留在银色外圈和黑色太阳能板上，暖光 LED 持续稳定发光。镜头缓慢推进，展示材质耐用和防水耐候特性。产品身份和 12 颗 LED 布局保持准确。时长 5 秒。",
    },
    shot_06_all_night_runtime: {
      first_frame_prompt: "使用所有上传参考图生成第 6 个镜头首帧。夜晚的庭院或花园步道，多盏太阳能地埋灯沿路径发出暖光，同一位女主在背景中享受庭院氛围。灯具是真实手掌大小的地埋灯，不是过大的圆盘。竖屏 9:16，超写实。",
      video_prompt: "夜晚庭院场景：女主沿着柔和灯光照亮的步道慢慢走过，并对温暖氛围微笑。灯光稳定发光，亮度真实，尺寸和位置保持一致。时长 5 秒。",
    },
    shot_07_cta: {
      first_frame_prompt: "使用所有上传参考图生成第 7 个镜头首帧。同一位女主在暖光庭院里对镜头微笑，一只手拿着太阳能 LED 地埋灯，身后有几盏已安装好的灯在发光。产品正面/顶部细节可见，保持手掌大小，无电线，背景是温馨户外夜景。友好的推荐式结尾，竖屏 9:16，超写实。无文字覆盖。",
      video_prompt: "女主对镜头给出友好推荐，举起产品一次，然后示意身后发光的步道。说完推荐语后，闭嘴自然微笑，停留一个不仓促的结尾节奏，然后平滑淡出到黑屏。轻微手持 UGC 镜头感，温暖实用的 CTA 氛围。产品和人物保持一致。时长 4 秒。台词结束后不要再次张嘴，不要突然结束。",
    },
  };
  script.shots = script.shots.map((shot) => ({ ...shot, ...(shotText[shot.id] || {}) }));
  return script;
}

function localizeT8Script(script) {
  script.title = "T8 茉莉绿茶 UGC 短视频";
  script.language = "西班牙语";
  script.target_audience = "适合想要清爽茶饮替代品的年轻女性，适用于居家办公下午茶、夏季冰箱常备饮品和低甜日常解渴场景。";
  script.hook_type = "反成分 Hook / 生活方式推荐";
  script.core_promise = "清新的茉莉绿茶风味，花香自然、口感干净清爽，比普通瓶装饮料更轻盈不腻，适合作为日常饮品。";
  const shotText = {
    shot_01_hook: {
      first_frame_prompt: "使用杯子比例参考图、角色参考卡、产品参考图和集成参考图作为严格依据，生成第 1 个镜头首帧。同一位女主在胸口高度手持 T8 茉莉绿茶，杯子是正常单人饮品大小，一只手自然拿住，logo 和 T8/Gourmet 文字可见。女主友好兴奋地看向镜头，呈现真实 UGC 开场感，温暖居家背景，竖屏 9:16，超写实。产品和人物必须与参考图一致。",
      video_prompt: "女主在胸口高度举着正常大小的 T8 茉莉绿茶杯，logo 朝向镜头，然后带着朋友分享式的兴奋感微微靠近。杯子保持真实单人饮品大小，不变大、不变形。轻微手持 UGC 镜头感。时长 4 秒。人物身份、产品标签、logo、杯盖、杯型和茶色保持一致。",
    },
    shot_02_product_show: {
      first_frame_prompt: "使用杯子比例参考图、角色参考卡、产品参考图和集成参考图作为严格依据，生成第 2 个镜头首帧。中近景产品展示：同一位女主在窗边胸口高度拿着 T8 茉莉绿茶，不要过于靠近镜头。T8 logo 和 Gourmet 文字可见，淡色茉莉茶汤、冰块或冷凝水可见。杯子相对于手和脸必须是正常单人饮品大小，不要巨大或像桶。竖屏 9:16，超写实。",
      video_prompt: "女主轻轻倾斜正常大小的 T8 茉莉茶杯，让茶色在光线下更清楚，然后稍微靠近脸部闻香。logo 保持可见。避免极端近距离导致杯子变形变大。时长 5 秒。产品身份和比例保持准确。",
    },
    shot_03_first_sip: {
      first_frame_prompt: "使用杯子比例参考图、角色参考卡、产品参考图和集成参考图作为严格依据，生成第 3 个镜头首帧。同一位女主第一次喝 T8 茉莉绿茶。杯子相对于手和嘴必须是真实正常的冰茶杯大小，不要过大；logo、杯型和杯盖保持可读。温暖室内光线，真实试饮反应，竖屏 9:16，超写实。",
      video_prompt: "女主慢慢喝一口正常大小的 T8 杯装茶，停顿一下，然后满意地点头。中近景镜头。杯子比例与前面镜头保持一致。时长 5 秒。T8 产品保持可见且一致。",
    },
    shot_04_clean_benefits: {
      first_frame_prompt: "使用杯子比例参考图、角色参考卡、产品参考图和集成参考图作为严格依据，生成第 4 个镜头首帧。同一位女主坐在干净的居家桌边，T8 茉莉绿茶杯放在旁边，周围可以有简单自然的茉莉或茶叶视觉元素，她用手指像是在数卖点。产品 logo 可见，杯子大小正常，人物脸和穿搭保持一致，温暖日光，竖屏 9:16，超写实。无文字覆盖。",
      video_prompt: "女主面对镜头，用手指数清爽卖点，T8 杯子清楚放在桌上。中景，温暖朋友式讲解。时长 5 秒。产品保持正常大小，logo 可见。",
    },
    shot_05_lifestyle: {
      first_frame_prompt: "使用杯子比例参考图、角色参考卡、产品参考图和集成参考图作为严格依据，生成第 5 个镜头首帧。同一位女主在简洁居家办公桌前，桌上有电脑或笔记本，T8 茉莉绿茶杯放在手边，比例真实，logo 朝向镜头。放松的下午生活方式氛围，同一人物身份和浅色穿搭，竖屏 9:16，超写实。",
      video_prompt: "女主在桌前工作，伸手拿起正常大小的 T8 杯子，轻松喝一口，然后带着平静的下午能量微笑。轻微手持 UGC 镜头感。时长 5 秒。产品比例和人物身份保持锁定。",
    },
    shot_06_recommend: {
      first_frame_prompt: "使用杯子比例参考图、角色参考卡、产品参考图和集成参考图作为严格依据，生成第 6 个镜头首帧。同一位女主带着俏皮、会心的微笑直视镜头，在胸口高度手持 T8 茉莉绿茶，不要太靠近镜头，logo 可读，温暖居家背景，同样的脸、发型和穿搭，竖屏 9:16，超写实。",
      video_prompt: "女主对镜头做出俏皮提醒，轻轻举起 T8 杯子一次。logo 保持可读，杯子保持正常大小。时长 4 秒。保持真实 UGC 推荐氛围。",
    },
    shot_07_cta: {
      first_frame_prompt: "使用杯子比例参考图、角色参考卡、产品参考图和集成参考图作为严格依据，生成第 7 个镜头首帧。同一位女主温暖微笑，一只手在胸口高度拿着 T8 茉莉绿茶杯，另一只手向下指示购买链接位置。产品 logo 可见，杯子比例正常，人物身份和穿搭一致，干净温暖的居家背景，竖屏 9:16，超写实。无文字覆盖。",
      video_prompt: "女主微笑，清楚拿着正常大小的 T8 杯子，鼓励地点头，然后向下指示链接位置。友好但不强推，有一点紧迫感。时长 4 秒。无屏幕文字、无水印。产品和人物保持一致。",
    },
  };
  script.shots = script.shots.map((shot) => ({ ...shot, ...(shotText[shot.id] || {}) }));
  return script;
}

function setProgress(value, label) {
  document.querySelector("#progress-fill").style.width = `${value}%`;
  document.querySelector("#progress-percent").textContent = `${value}%`;
  document.querySelector("#progress-label").textContent = label;
}

function renderScriptTabs() {
  const container = document.querySelector("#script-tabs");
  container.innerHTML = jobs
    .map(
      (job, index) => `
        <button type="button" class="${index === selectedJobIndex ? "active" : ""}" data-script-index="${index}">
          ${job.name}
        </button>
      `,
    )
    .join("");

  container.querySelectorAll("[data-script-index]").forEach((button) => {
    button.addEventListener("click", () => selectScript(Number(button.dataset.scriptIndex)));
  });
}

function selectScript(index) {
  if (!jobs[index]) return;
  selectedJobIndex = index;
  renderScriptTabs();
  renderScriptEditor(parseScript(jobs[index]));
  document.querySelector("#script-status").textContent = `${jobs[index].name} · 可编辑`;
}

function field(label, key, value, multiline = false) {
  const safeValue = String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
  const input = multiline
    ? `<textarea data-field="${key}">${safeValue}</textarea>`
    : `<input data-field="${key}" value="${safeValue}" />`;
  return `<label class="script-field"><span>${label}</span>${input}</label>`;
}

function shotField(label, key, value) {
  const safeValue = String(value || "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
  return `<label><span>${label}</span><textarea data-shot-field="${key}">${safeValue}</textarea></label>`;
}

function renderScriptEditor(script) {
  const editor = document.querySelector("#script-editor");
  const shots = Array.isArray(script.shots) ? script.shots : [];
  editor.innerHTML = [
    field("产品 ID", "product_id", script.product_id || ""),
    field("标题", "title", script.title || ""),
    field("语言", "language", script.language || ""),
    field("目标用户", "target_audience", script.target_audience || "", true),
    field("Hook 类型", "hook_type", script.hook_type || ""),
    field("核心卖点", "core_promise", script.core_promise || "", true),
    ...shots.map((shot, index) => {
      const shotId = shot.id || `shot_${String(index + 1).padStart(2, "0")}`;
      return `
        <section class="shot-editor" data-shot-id="${shotId}">
          <h3>${index + 1}. ${shotTitle(shotId)}</h3>
          ${shotField("口播文案", "voiceover", shot.voiceover || "")}
          ${shotField("首帧画面", "first_frame_prompt", shot.first_frame_prompt || "")}
          ${shotField("视频动作", "video_prompt", shot.video_prompt || "")}
        </section>
      `;
    }),
  ].join("");
}

function shotTitle(id) {
  const names = {
    shot_01_hook: "开场钩子",
    shot_02_no_wiring_install: "安装演示",
    shot_02_product_show: "产品展示",
    shot_03_solar_auto_on: "自动亮灯",
    shot_03_first_sip: "首次试饮",
    shot_04_warm_led_ambience: "氛围效果",
    shot_04_clean_benefits: "卖点说明",
    shot_05_weather_durable: "耐候防水",
    shot_05_lifestyle: "生活场景",
    shot_06_all_night_runtime: "续航展示",
    shot_06_recommend: "推荐理由",
    shot_07_cta: "结尾引导",
  };
  return names[id] || id;
}

function saveCurrentScript() {
  const job = jobs[selectedJobIndex];
  if (!job) return;
  const text = scriptToJsonFromForm();
  try {
    JSON.parse(text);
  } catch (error) {
    document.querySelector("#script-status").textContent = `JSON 格式错误：${error.message}`;
    return;
  }
  job.scriptText = text;
  window.localStorage.setItem(scriptStorageKey(job), text);
  document.querySelector("#script-status").textContent = `${job.name} · 已保存`;
}

function resetCurrentScript() {
  const job = jobs[selectedJobIndex];
  if (!job) return;
  job.scriptText = job.originalScriptText;
  window.localStorage.removeItem(scriptStorageKey(job));
  renderScriptEditor(parseScript(job));
  document.querySelector("#script-status").textContent = `${job.name} · 已恢复原始脚本`;
}

function continueFromScript() {
  saveCurrentScript();
  const job = jobs[selectedJobIndex];
  if (!job) return;
  job.value = Math.max(job.value, 18);
  renderJobs();
  setProgress(Math.round(jobs.reduce((sum, item) => sum + item.value, 0) / jobs.length), "基于保存脚本继续生成");
  document.querySelector("#output-file").textContent = `${job.name} 已进入生成队列`;
}

function renderJobs() {
  const container = document.querySelector("#jobs");
  if (!jobs.length) {
    container.innerHTML = `<div class="empty">product 文件夹里还没有产品项目</div>`;
    return;
  }

  container.innerHTML = jobs
    .map((job, index) => {
      const status = job.value >= 100 ? "完成" : job.value > 0 ? "生成中" : "等待开始";
      return `
        <div class="job" data-job="${index}">
          <div class="job-info">
            <strong>${job.name}</strong>
            <span>${status} · ${job.value}%</span>
          </div>
          <div class="job-path">${job.path} · ${job.fileCount} files</div>
          <div class="job-track"><div style="width:${job.value}%"></div></div>
        </div>
      `;
    })
    .join("");
}

function startRun() {
  window.clearInterval(timer);
  document.querySelector("#output-file").textContent = "生成中...";
  jobs.forEach((job) => {
    job.value = 0;
  });
  renderJobs();
  setProgress(0, "总进度");

  timer = window.setInterval(() => {
    jobs.forEach((job) => {
      if (job.value < 100) {
        job.value = Math.min(100, job.value + job.speed);
      }
    });
    renderJobs();
    const total = jobs.length ? Math.round(jobs.reduce((sum, job) => sum + job.value, 0) / jobs.length) : 0;
    const done = jobs.length > 0 && jobs.every((job) => job.value >= 100);
    setProgress(total, done ? "全部完成" : "并行生成中");

    if (done) {
      window.clearInterval(timer);
      document.querySelector("#output-file").textContent = `${jobs.length} 个产品视频已生成到输出文件夹`;
    }
  }, 850);
}

function stopRun() {
  window.clearInterval(timer);
  setProgress(0, "已停止");
  jobs.forEach((job) => {
    job.value = 0;
  });
  renderJobs();
  document.querySelector("#output-file").textContent = "尚未生成";
}

async function chooseInputFolder() {
  const picker = document.querySelector("#input-picker");
  picker.click();
}

async function chooseOutputFolder() {
  if (!window.showDirectoryPicker) {
    document.querySelector("#output-folder").value = "当前浏览器不支持输出目录选择，请使用桌面版或手动输入";
    return;
  }

  try {
    const handle = await window.showDirectoryPicker({ mode: "readwrite" });
    document.querySelector("#output-folder").value = handle.name;
  } catch {
    // User cancelled.
  }
}

document.querySelector("[data-action='batch-run']").addEventListener("click", startRun);
document.querySelector("[data-action='stop-run']").addEventListener("click", stopRun);
document.querySelector("[data-action='choose-input']").addEventListener("click", chooseInputFolder);
document.querySelector("[data-action='choose-output']").addEventListener("click", chooseOutputFolder);
document.querySelector("[data-action='save-script']").addEventListener("click", saveCurrentScript);
document.querySelector("[data-action='reset-script']").addEventListener("click", resetCurrentScript);
document.querySelector("[data-action='continue-from-script']").addEventListener("click", continueFromScript);

document.querySelector("#input-picker").addEventListener("change", (event) => {
  const files = Array.from(event.target.files || []);
  if (!files.length) return;
  const firstPath = files[0].webkitRelativePath || files[0].name;
  const folderName = firstPath.split("/")[0] || "已选择文件夹";
  document.querySelector("#input-folder").value = `${folderName} (${files.length} files)`;
});

loadProducts();
