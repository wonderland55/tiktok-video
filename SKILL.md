---
name: ecommerce-shortvideo
description: 批量生成电商口播短视频。必须先完成口播脚本/shot脚本，再进入产品参考图、角色/场景集成参考图、shot首帧、ITV视频生成和归档。适用于：用户想快速量产电商带货视频、不知道卖什么产品需要随机推荐、已有产品链接或产品图需要生成带货短视频。
---

# 电商口播短视频 · 批量生成技能

## 核心职责

接收产品关键词/产品图 → 先生成并确认完整口播脚本和 shot 脚本 → 生成产品锁定参考 → 生成角色/场景/产品集成参考 → 分阶段并行生成 shot 首帧 → ITV 批量生成视频 → 下载归档。

**硬规则：脚本是第一步。**

任何产品图、角色图、integrated reference、shot 首帧、视频片段都必须在脚本计划确认后再生成。测试阶段每个阶段都要等用户确认后再进入下一步。

---

## 0. 产品输入与推荐

### 0.1 用户输入模式

用户直接提供：
- 产品名称：如"瑜伽裤"、"电动剃毛器"
- 产品链接：提取产品类型和核心卖点
- 产品描述：功能、适用人群、使用场景

### 0.2 随机推荐模式

当用户说"随机"、"随便"、"不知道卖什么"，从以下品类池中随机选取：

| 品类 | 代表产品 | Hook类型 |
|------|---------|---------|
| 美容仪器 | 脱毛仪、射频仪、微电流提拉仪 | Age/life stage hook |
| 个护电器 | 剃毛器、鼻毛剪、洁面仪 | 双产品悬念 |
| 健康理疗 | 按摩仪、足浴盆、颈椎枕 | 第三人体验 |
| 美发工具 | 直发梳、卷发棒、吹风机 | 过程变化 |
| 贴身衣物 | 胸贴、瑜伽裤、塑身衣 | Holy grail hook |
| 泳装 | 连体泳衣、比基尼、防晒泳衣 | Identity hook / 对话型 |
| 首饰珠宝 | 防水项链、淡水珍珠耳环、叠戴手链 | Test/challenge hook |
| 鞋类 | 平底鞋、通勤跟鞋、赤足跑鞋 | Breakup hook / Stop hook |
| 健康补剂 | 益生菌、胶原蛋白、电解质饮品 | Identity hook |
| 功能性饮品 | 无添加鸡尾酒、草本饮料、气泡水 | 生活方式 / 反成分 hook |
| 3C配件 | 音箱、麦克风、充电宝 | 即时功能 |
| 厨房电器 | 榨汁杯、多功能锅、咖啡机 | 使用场景 |
| 家居好物 | 除螨仪、折叠熨斗、加湿器 | 便携展示 |

**随机输出格式：**
```
🎲 随机推荐产品：[品类] - [具体产品]
📌 核心卖点：1. ... 2. ... 3. ...
⚡ 建议Hook：...
```

---

## 1. 分阶段生成流程

### 1.1 集成参考图优先流程（推荐新版）

参考 `shortdrama-agent` 的 storyboard/control-sheet-first 思路，新版电商视频使用 **script-first + integrated-reference** 流程：

```
产品信息 / 产品图
        ↓
script → 00_script_plan.md / 00_script_plan.json
        ↓
产品参考图 / 白底多视角产品锁定图
        ↓
尺寸/比例参考 + 角色参考
        ↓
gpt-image-2 / nano-banana-2 → 00_integrated_reference.jpg
        ↓
gpt-image-2 / nano-banana-2 + references → 每个 shot 首帧
        ↓
veo3.1 + shot 首帧 + ITV prompt + voiceover → 视频片段
        ↓
ffmpeg → 最终成片
```

执行入口：

```bash
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage script
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage product-sheet
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage scale-reference
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage integrated
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage character
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage first-frames --workers 3
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage videos --workers 3
python3 integrated_reference_workflow.py --config configs/t8_jasmine_integrated.json --stage concat
```

测试阶段必须逐条确认：
- 先确认 `script/00_script_plan.md`
- 再确认产品参考图
- 再确认尺寸/比例参考
- 再确认 integrated reference
- 再确认角色参考
- 再确认 shot 首帧
- 最后才生成 veo3.1 视频

如果直接运行非 `script` 阶段而脚本不存在，runner 会报错要求先执行 `--stage script`。

默认示例是瑜伽裤，也可以通过 `--config product_config.json` 提供新产品配置。

```
┌─ Phase 0: 产品输入───────────────────────────────────────┐
│  产品图 / 链接 / 品类 / 目标人群 / 核心卖点              │
└──────────────────────────────────────────────────────────┘
                          ↓
┌─ Phase 1: 脚本计划（第一步，必须确认）──────────────────┐
│  Hook 类型、目标人群、完整口播、shot 顺序、TTI/ITV任务  │
│  输出：script/00_script_plan.md + 00_script_plan.json    │
└──────────────────────────────────────────────────────────┘
                          ↓
┌─ Phase 2: 产品锁定参考──────────────────────────────────┐
│  白底多视角产品图、logo/文字/标签/材质/尺寸细节          │
│  有真实产品图时优先用真实图做确定性产品参考              │
└──────────────────────────────────────────────────────────┘
                          ↓
┌─ Phase 3: 尺寸/角色/集成参考────────────────────────────┐
│  尺寸比例参考 + 角色参考 + 16:9 integrated reference      │
│  integrated reference 必须嵌入产品锁定图                  │
└──────────────────────────────────────────────────────────┘
                          ↓
┌─ Phase 4: 首帧生成（可并行，依赖全部参考）──────────────┐
│  每个 shot = 脚本 + 产品图 + 尺寸图 + 角色图 + 集成图     │
└──────────────────────────────────────────────────────────┘
                          ↓
┌─ Phase 5: 视频生成（可并行，依赖首帧确认）──────────────┐
│  每个首帧 + video prompt + 口播 → veo3.1 → mp4           │
└──────────────────────────────────────────────────────────┘
                          ↓
┌─ Phase 6: 视频合并──────────────────────────────────────┐
│  shot_01..N 按脚本顺序合并 → 完整口播视频.mp4            │
└──────────────────────────────────────────────────────────┘
```

---

## 1.5 Hook 类型库

生成口播前先选定 Hook 类型，再套入对应模板。

| Hook 类型 | 触发条件 | 模板结构 | 真实示例 |
|-----------|---------|---------|---------|
| **Stop hook** | 用户有错误习惯/旧产品可替换 | "Stop [doing X]. [Pain consequence]. [产品] changes that." | "Stop wearing those heavy, stuffy sneakers. Your feet deserve better." |
| **Breakup hook** | 产品能替代用户长期忍受的痛点 | "I am officially breaking up with [旧解决方案] today." | "I am officially breaking up with my painful work heels today." |
| **Identity hook** | 产品针对特定生活方式人群 | "I used to be [旧身份]. Not anymore. Meet [产品]." | "I used to be the sneakers under the desk girl. Not anymore." |
| **Holy grail hook** | 产品解决长期未被满足的需求 | "I finally found the holy grail of [品类]." | "I finally found the holy grail of everyday flats." |
| **Test/challenge hook** | 产品有可验证的功能声明 | "They claim [功能]. Let's put it to the test. [时长] later — [结果]." | "Let's put it to the test. I've been wearing it non-stop two weeks. No green neck, no fading." |
| **Age/life stage hook** | 产品针对特定年龄/人生阶段 | "If you just [life milestone] and feel [symptom], stop scrolling." | "If you just turned 40 and feel like your face is literally sliding downwards, stop scrolling." |
| **对话型 hook** | 产品适合口碑/社交推荐场景 | 路人提问 → KOL 回应 → 功能介绍 → CTA（双人剧情格式） | "Hey girl, can I ask where you got your swimsuit? — I just found Bloomchic recently and honestly..." |
| **反成分 hook** | 产品卖点是"无添加"/"纯净" | "No [bad ingredient]. No [side effect]. Just [clean benefit]." | "Zero artificial additives. No weird chemical burn. It's just clean." |

### Hook 选择原则
- 同一品类优先使用不同 hook 变体，避免同质化
- 对话型适合泳装、服饰类；Test/challenge 适合有具体功能声明的产品
- Age/life stage hook 转化率高但受众窄，适合美容仪、营养补剂

---

## 1.6 口播公式

每句口播遵循：`[技术特征] + [动作动词] + [身体感受 / 情感结果]`

**示例转化：**
| 技术特征 | → | 口播句式 |
|---------|---|---------|
| TPU midsole | → | "absorbs impact like a premium running shoe" |
| lingerie cotton heel wrap | → | "forget band-aids — your heel never rubs" |
| lifetime color warranty | → | "jewelry you literally never have to take off" |
| high-waist anti-roll elastic | → | "stays in place no matter how you move" |
| built-in non-removable padding | → | "no awkward adjustments at the beach" |
| microcurrent technology | → | "you can literally feel it lifting instantly" |

**痛点档案（生成角色卡前必填）：**
```
目标人群：[年龄段] [生活身份，如 corporate girly / wide feet / lazy girl]
核心痛点：[一个具体、可视化的问题，如 "green neck from cheap earrings"]
情感诉求：[舒适 / 自信 / 省心 / 社交认可]
```

---

## 1.7 CTA 语句库

按情感调性分类，按需选用：

| 调性 | CTA 示例 |
|------|---------|
| 体贴/利他 | "Do your feet a massive favor and try a pair. You can thank me later." |
| 紧迫/季节 | "Grab yours now because summer is not waiting for you sis." |
| 宣言/转折 | "Your cover-up era ends today. Get yours now." |
| 社群/闺蜜 | "Stop waiting until you feel ready. Visit [brand].com and thank me later." |
| 稀缺/促销 | "We've got free worldwide shipping right now, go grab yours before it's gone." |
| 简洁直接 | "Shop now." / "Link is right below." |

---

## 2. 角色卡生成规范

### 2.1 角色描述模板

```
[年龄] [体型]女性，[发型]，[妆容]，
穿[服装]，
[表情]，
[场景背景]，
[光照]，
[景别]，
[风格]
```

### 2.2 角色卡变体

**A. 全身站立**
```
A healthy fit woman, 26 years old, with a high ponytail of long brown hair, natural light makeup, wearing a black seamless sports bra and black high-waist yoga pants, standing with hands on hips, confident smile, bright modern home gym with mirrors and natural light, full body shot, 9:16 vertical
```

**B. 面部特写**
```
Close-up portrait of a woman with a high ponytail and light natural makeup, looking directly at camera with a warm confident smile, neutral bright background, soft natural lighting, beauty photography style, 9:16 vertical
```

**C. 运动状态**
```
A healthy fit woman with a high ponytail wearing a black sports bra and black high-waist yoga pants, mid-action with focused determined expression, slight movement blur, modern home gym setting, candid photography, 9:16 vertical
```

### 2.3 场景卡模板

**主场景：健身房**
```
A bright modern home gym room with large mirrors on one wall, minimal Scandinavian design, white walls with natural wood accents, a yoga mat on the floor, a few potted plants in corners, large windows letting in soft natural daylight, clean and airy atmosphere, 9:16 vertical
```

**辅场景：卧室**
```
A bright cozy bedroom with natural light coming through sheer curtains, a neatly made bed with white linens, a wooden wardrobe in background, a yoga mat on the floor near the window, warm and inviting atmosphere, lifestyle aesthetic, 9:16 vertical
```

### 2.4 产品卡模板

**裤子整体**
```
A pair of black high-waist yoga pants held up by hands, showing the full length and compression fit design, sleek minimal style, matte black fabric, seamless construction visible at waistband and ankles, white clean background, product photography, 9:16 vertical
```

**腰部特写**
```
Close-up of black high-waist yoga pants waistband, showing the seamless anti-roll elastic band design, fabric texture visible, the waist sits at midriff, matte black finish, against skin-toned background, product photography lighting, sharp focus, 9:16 vertical
```

---

## 3. API 调用配置

### 3.1 gribo 中转站配置

```python
GRIBO_API_KEY = os.environ["GRIBO_API_KEY"]  # 从环境变量读取，不写入代码
GRIBO_BASE_URL = "https://www.gribo.top/v1"
IMAGE_MODEL = "gemini-3.1-flash-image-preview"
```

### 3.2 API 调用函数

```python
def generate_image(prompt, output_path, reference_images=None):
    """使用 gribo API 生成图片"""
    url = f"{GRIBO_BASE_URL}/chat/completions"

    content_parts = []
    if reference_images:
        for ref_b64 in reference_images:
            content_parts.append({
                "type": "image_url",
                "image_url": {"url": f"data:image/jpeg;base64,{ref_b64}"}
            })

    content_parts.append({"type": "text", "text": prompt})

    payload = {
        "model": IMAGE_MODEL,
        "messages": [{"role": "user", "content": content_parts}],
        "max_tokens": 8192
    }

    response = requests.post(url, headers=headers, json=payload, timeout=180)
    # 解析返回的 base64 图片
    ...
```

---

## 4. 批量生成脚本

### 4.1 执行命令

```bash
cd [产品目录]
python3 generate_batch.py
```

### 4.2 并行配置

| Phase | 内容 | 并行度 | 依赖 |
|-------|------|--------|------|
| Phase 1 | 肖像×3 + 场景×2 + 产品×1 | 6路并行 | 无 |
| Phase 2 | 角色设定表 | 1路串行 | Phase 1 肖像完成 |
| Phase 3 | 7个镜头图片 | 7路并行 | Phase 2 完成 |
| Phase 4 | 7个视频（含口播） | 7路并行 | Phase 3 完成 |
| Phase 5 | ffmpeg 合并完整视频 | 串行 | Phase 4 完成 |

### 4.3 目录结构

```
[产品]_batch/
├── images/
│   ├── Phase1_基础素材/
│   │   ├── 1a_char_full.png      # 角色图A
│   │   ├── 1b_char_face.png      # 角色图B
│   │   ├── 1c_char_action.png    # 角色图C
│   │   ├── 2a_scene_gym.png      # 场景：健身房
│   │   ├── 2b_scene_bedroom.png  # 场景：卧室
│   │   ├── 3a_product_pants.png  # 产品：裤子
│   │   ├── 3b_product_waist.png  # 产品：腰部
│   │   └── 3c_product_fabric.png # 产品：面料
│   ├── Phase2_角色卡/
│   │   └── 4_char_card.png       # 统一角色卡
│   └── Phase3_镜头/
│       ├── shot_01_hook.png
│       ├── shot_02_elastic.png
│       ├── shot_03_standing.png
│       ├── shot_04_squat.png
│       ├── shot_05_bend.png
│       ├── shot_06_talk.png
│       └── shot_07_cta.png
├── generate_batch.py             # 批量生成脚本
├── 角色场景产品.md                # 角色/场景/产品定义
├── 口播文案.md                   # 中英双语口播
├── 分阶段生成流程.md             # 流程文档
└── generation_results.json       # 生成结果记录
```

---

## 5. TTI 提示词公式

### 5.1 TTI 公式

```
[主体描述] + [动作/姿态] + [产品细节] + [环境/场景] + [景别/构图] + [光照] + [风格/质感]
```

### 5.2 ITV 公式

```
[起始状态描述] + [运动/动作指令] + [镜头运动] + [时长/节奏] + [氛围]
```

---

## 6. 7镜头标准结构

> 以下为瑜伽裤示例。实际生成时根据品类替换口播和演示动作，hook 从 1.5 节选取。

### 镜头1 · HOOK（0-3s）
- **画面**：面对镜头，直视，情绪饱满
- **口播示例（按品类选）**：
  - 瑜伽裤："Stop wasting money on leggings that just slip down."
  - 鞋类："I am officially breaking up with my painful work heels today."
  - 首饰："I literally ruined my favorite necklace by sweating in it last month."
  - 泳装（对话型）："Hey girl, can I ask where you got your swimsuit?"
- **TTI**：[角色卡] + [场景：卧室/街头] + 强烈表情，直视镜头

### 镜头2 · 痛点共鸣（3-6s）
- **画面**：表情流露共情，可配旧产品或空手
- **口播**：点出目标人群具体痛点（参考痛点档案）
- **TTI**：[角色卡] + [场景] + 皱眉/无奈表情

### 镜头3 · 产品出场（6-10s）
- **画面**：手持或穿着产品，正面展示
- **口播**："Meet [产品名]. / Then I found [品牌]."
- **TTI**：[角色卡] + [场景] + [产品图] + 惊喜表情

### 镜头4 · 功能演示（10-18s）
- **画面**：核心功能可视化（弹力拉伸/行走测试/防水实验/佩戴对比）
- **口播**：[技术特征] + [动作动词] + [身体感受]（套用 1.6 口播公式）
- **TTI**：[角色卡] + [场景] + [产品细节特写]

### 镜头5 · 时长/社会证明（18-22s）
- **画面**：日常场景叠加（办公室/健身/户外）
- **口播**："I've been wearing these for [时长/里程] — zero [痛点]."
- **TTI**：[角色卡] + [多场景切换] + 自信表情

### 镜头6 · 卖点总结（22-26s）
- **画面**：面部特写，手势强调关键词
- **口播**："[Feature 1]. [Feature 2]. And [最强卖点]."
- **TTI**：[角色卡面部] + 明亮背景 + 手势

### 镜头7 · CTA（最后3-5s）
- **画面**：举产品/指向下方，笑容
- **口播**：从 1.7 CTA 语句库选取匹配调性的句子
- **TTI**：[角色卡] + [场景：卧室/户外] + [产品]

---

## 7. 产品品类差异化策略

| 产品品类 | 最佳Hook | 核心演示方式 | 痛点关键词 | CTA调性 | 建议镜头数 |
|---------|---------|------------|----------|---------|-----------|
| 美容仪器 | Age/life stage hook | 5分钟使用流程+即时对比 | "face sliding downwards" / "10-step routine" | 宣言/转折 | 7 |
| 个护电器 | 双产品悬念 | 同一皮肤A/B对比 | 节日降价 | 6 | 6 |
| 健康/按摩 | Identity hook | 第三方体验反应 | 礼品+闪购 | 体贴/利他 | 6 |
| 美发工具 | Stop hook | 进行时变化过程 | "bad hair day" | 品牌+生活改善 | 7 |
| 贴身衣物/瑜伽裤 | Holy grail hook | 穿着全身展示+动态测试 | "slipping down" / "no pockets" | 体贴/利他 | 7 |
| 泳装 | Identity hook / 对话型 | 穿着展示+功能说明 | "nothing ever fit right" / "feel worse about myself" | 社群/闺蜜 | 5-6 |
| 鞋类 | Breakup hook / Stop hook | 行走测试+时长证明 | "zero blisters" / "wide feet" / "10,000 steps" | 体贴/利他 | 6-7 |
| 首饰珠宝 | Test/challenge hook | 防水/防汗长周期测试展示 | "turns my ears green" / "tarnishing" | 稀缺/促销 | 5 |
| 健康补剂 | Identity hook | 使用前后身体感受对比 | "extreme bloating" / "gut out of balance" | 宣言/转折 | 6 |
| 功能性饮品 | 反成分 hook | 开瓶/调制过程+试喝反应 | "sugar crashes" / "artificial stuff" | 生活方式 | 5 |
| 3C/音箱 | RGB灯效 | 即时功能演示 | — | 节日+便携 | 6 |
| 3C配件 | 评论回复 | A/B对比 | — | 涨价恐吓 | 5 |
| 厨房电器 | 使用场景 | 快速演示 | — | 限时优惠 | 6 |
| 家居好物 | 便携展示 | 折叠/多功能 | — | 早鸟价 | 5 |

---

## 8. 执行检查清单

### Phase 0：产品输入
- [ ] 确认产品信息
- [ ] 确认产品图/链接/品类/目标人群/核心卖点
- [ ] 确认使用的图片模型和视频模型
- [ ] 创建输出目录结构

### Phase 1：脚本计划
- [ ] 运行 `--stage script`
- [ ] 检查 `script/00_script_plan.md`
- [ ] 确认 hook、口播语言、shot 数量、每个 shot 的画面任务和视频动作任务
- [ ] 用户确认脚本后再进入任何视觉生成

### Phase 2：产品锁定参考
- [ ] 运行 `--stage product-sheet`
- [ ] 产品图必须包含多视角、尺寸、材质、logo/文字/标签细节
- [ ] 如果有真实产品图，优先用真实产品图或确定性拼版锁定，不依赖 AI 猜测

### Phase 3：尺寸/角色/集成参考
- [ ] 运行 `--stage scale-reference` 锁定产品真实比例
- [ ] 运行 `--stage integrated`，推荐 16:9 control board，且必须嵌入产品锁定图
- [ ] 运行 `--stage character` 锁定人物身份

### Phase 4：首帧
- [ ] 运行 `--stage first-frames --workers N`
- [ ] 确认产品尺寸一致、logo/文字一致、人物一致、场景不变形
- [ ] 有问题只重跑对应 `--shot shot_id`

### Phase 5：视频
- [ ] 用户确认所有首帧后，运行 `--stage videos --workers N`
- [ ] 确认 veo3.1 片段产品不变形、人物不漂移、口播和动作匹配
- [ ] 所有带口播镜头必须在 prompt 中写明：台词结束后闭嘴、自然微笑、保持 1-1.5 秒稳定尾帧；CTA 结尾禁止说完后再次张嘴，并需要自然停顿后平滑淡出黑屏，不能仓促结束
- [ ] 如果发现末尾口型异常，优先只修复该 shot：裁掉异常尾巴，用最后一个正常闭嘴帧冻结补齐并淡出，不重跑全片

### Phase 6：合并
- [ ] 运行 `--stage concat`
- [ ] 按脚本顺序合并最终视频

### 完成后
- [ ] 汇总所有文件
- [ ] 记录失败项
- [ ] 生成最终报告
