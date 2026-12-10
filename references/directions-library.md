# 方向库（挑现成的改，别每次从零想关键词）

每条给：能用的 GitHub 搜索语法 + 判断「真有用」的标准。
`{since}` = 今天减 window_days，`{since7}` = 今天减 7 天。

## 搜索语法速查

| 语法 | 用途 |
|---|---|
| `created:>{since}` | 只看时间窗内新建的库（真·新品） |
| `pushed:>{since7}` | 看最近还在提交的（老库复活也算） |
| `stars:>50` | 直接卡热度，省得看一堆实验品 |
| `language:python` / `language:typescript` | 按技术栈过滤 |
| `topic:comfyui` / `topic:rag` | 按标签过滤 |
| `in:readme 关键词` | 关键词出现在 README 里 |

中文关键词不用手动编码，`discover` 会自动处理，直接写中文即可。

## 方向块

### A. ComfyUI 节点 / 工作流
```
comfyui created:>{since}
comfyui pushed:>{since7} stars:>50
topic:comfyui created:>{since}
```
判定：有 `.json` 工作流或明确节点清单；README 写清显存档位；作者有实机数据。

### B. 开源视频生成 / 首尾帧 / 一致性
```
video generation created:>{since}
wan OR hunyuan OR ltx OR mochi created:>{since}
first last frame video created:>{since}
```
判定：给量化权重或显存档位（能不能跑在 16G 卡上）；有没有 ComfyUI 接入。

### C. 视频创作自动化（分镜/字幕/配音/剪辑）
```
分镜 created:>{since}
storyboard created:>{since}
subtitle created:>{since7} stars:>100
```
判定：能否吃本地素材、是否要付费 API、能不能接本地 TTS/Whisper。

### D. 招投标 / 技术方案文档自动化
```
投标 created:>{since}
标书 created:>{since}
tender bid created:>{since}
docx generation created:>{since}
```
判定：区分「找标（标讯聚合）」和「写标（生成正文）」——两个方向价值不同。看是否支持 Word 导出、评分点对照、废标检查。

### E. 电商 / 文创 / 内容运营
```
小红书 created:>{since7}
ecommerce image created:>{since}
batch image processing created:>{since}
```
判定：是否纯本地（不烧 API）；平台自动化要标风控/封号风险。

### F. Agent 记忆 / 知识库 / 本地 RAG
```
agent memory created:>{since}
local rag created:>{since}
```
判定：能不能离线、要不要 Docker/数据库、和用户现有方案比是不是更省事（换方案成本要算进去）。

## 换行业怎么改（三步）

1. 把使用者的三件事写成 `audience.jobs`（动词开头，越具体越好）。
2. 每个 job 配 1~2 个方向块：照上面结构写 `queries` + `min_stars` + `why`。
3. `why` 必须写「对他的哪件事有用」，否则下期打分就会飘。

## 打分口径示例

| 等级 | 例子 |
|---|---|
| 高 | 正好补他正在做的环节，权重/硬件已有，30 分钟能验证 |
| 中 | 方向对但要装新环境、要付费 Key、或只解决边角 |
| 低（不报） | 需要 A100、需要 Mac、纯论文代码、只有 3 星 |
