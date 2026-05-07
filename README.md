# TikTok Video Batch Generator

本地电商短视频批量生成工作流原型。

## 当前能力

- 按 `product/` 子文件夹组织产品，一个文件夹对应一个产品项目。
- 每个产品显示独立进度条，并支持并行进度展示。
- 脚本分页编辑：用户看到中文字段，口播文案保持原文。
- 前端保存脚本到浏览器 `localStorage`，后续可接 FastAPI 写回 JSON。
- 本地极简 UI 位于 `console-app/`。
- 核心生成脚本保留在根目录：
  - `integrated_reference_workflow.py`
  - `ecommerce_video_engine.py`
  - `generate_acestep_bgm.py`

## 本地预览 UI

```bash
python3 -m http.server 3100 --bind 127.0.0.1
```

打开：

```text
http://127.0.0.1:3100/console-app/
```

## 目录说明

```text
console-app/          极简本地控制台原型
configs/              产品工作流配置
product/              产品输入文件夹，每个子文件夹是一个产品
integrated_runs/      仅保留脚本计划，不提交生成输出大文件
```

## 下一步

- 接 FastAPI 后端。
- 将保存脚本写回 `integrated_runs/<project>/script/00_script_plan.json`。
- 将“开始生成”接入真实批处理队列。
- 支持多台电脑 worker 并行处理。
