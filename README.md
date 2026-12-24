# Claude Code Skills 技能文档

本文档介绍本项目安装的所有 Skill 的作用和使用场景。

---

## 目录

1. [a-stock-final-form](#1-a-stock-final-form-a股最终投资形态筛选器) - A股最终投资形态筛选器
2. [darwin-skill](#2-darwin-skill-技能自动优化器达尔文skill-20) - 技能自动优化器
3. [docx](#3-docx-word-文档处理) - Word 文档处理
4. [frontend-design](#4-frontend-design-前端界面设计) - 前端界面设计
5. [novel-writing](#5-novel-writing-长篇小说写作工作流) - 长篇小说写作工作流
6. [pdf](#6-pdf-pdf-处理) - PDF 处理
7. [pptx](#7-pptx-powerpoint-处理) - PowerPoint 处理
8. [refined-lifestyle-stock-selection](#8-refined-lifestyle-stock-selection-精致生活选股) - 精致生活选股
9. [shiji-jiucai-dynamic](#9-shiji-jiucai-dynamic-史诗级韭菜投资方法论) - 港股价值投资
10. [skill-creator](#10-skill-creator-技能创建工具) - 技能创建工具
11. [web-access](#11-web-access-联网操作) - 联网操作
12. [xlsx](#12-xlsx-excel-表格处理) - Excel 表格处理

---

## 1. a-stock-final-form - A股最终投资形态筛选器

**描述**: A股「最终投资形态」四要素筛选器。当用户要求筛选A股、选股、找低PB高股息股票、分析央企国企投资价值、分析银行板块危机时触发。

**触发场景**:
- 筛选A股标的
- 选股、找低PB高股息
- 分析央企国企投资价值
- 分析银行板块危机

**核心框架**: 四要素（资产垫+商业模式+现金流回收+资产兑现）

**使用方式**:
```bash
python3 /Users/qinghemaiyue/.openclaw/skills/a-stock-final-form/scripts/screen.py
```

---

## 2. darwin-skill - 技能自动优化器（达尔文.skill 2.0）

**描述**: 自主 skill 优化器。对 SKILL.md 做 9 维评分、爬山式迭代改进、实测验证，并生成可视化成果卡片。

**触发场景**:
- 优化 skill、帮改 skill
- skill 评分、打分、质量检查
- 自动优化、skill review
- 提及「达尔文」「darwin」

**评估 Rubric（9 维度，总分 100）**:
- **结构维度（59 分）**：Frontmatter 质量、工作流清晰度、失败模式编码、检查点设计、可执行具体性、资源整合度
- **效果维度（35 分）**：整体架构、实测表现（用测试 prompt 实际跑，对比无 skill 基线）
- **Meta-skill 维度（6 分）**：反例与黑名单（必须写「不要做什么」）

**核心机制**:
- 爬山式迭代 + git 版本控制，改进后总分严格更高才保留
- 独立 judge 子 agent 盲评，避免「自己改自己评」
- 测试 prompt 实测验证，收益递减自动停止
- 人在回路检查点，关键决策由用户确认
- 附带 Runtime 适配性红线扫描

**设计依据**: Microsoft Research SkillLens（arXiv 2605.23899）+ SkillOpt（arXiv 2605.23904）
**来源**: https://github.com/alchaincyf/darwin-skill

---

## 3. docx - Word 文档处理

**描述**: 创建、读取、编辑和处理 Word 文档 (.docx 文件)。

**触发场景**:
- 创建 Word 文档
- 编辑 .docx 文件
- 添加目录、页眉页脚
- 插入图片
- 查找替换
- 跟踪修订和批注
- 报告、备忘录、信函、模板

**核心工具**:
- docx-js：创建新文档
- pandoc：文本提取
- LibreOffice：格式转换
- XML 直接编辑：高级修改

---

## 4. frontend-design - 前端界面设计

**描述**: 创建独特的、生产级的前端界面，具有高设计质量。避免通用的 "AI slop" 美学。

**触发场景**:
- 构建网页组件
- 创建落地页
- 仪表盘开发
- React/Vue 组件
- 样式美化

**设计原则**:
- **Typography**: 选择独特有个性的字体，避免 Arial、Inter 等通用字体
- **Color & Theme**: 使用 CSS 变量，一致的配色方案
- **Motion**: 动画和微交互，CSS-only 方案优先
- **Spatial Composition**: 不对称布局、负空间、重叠效果
- **Differentiation**: 令人难忘的独特设计

**注意**: 避免 AI slop 特征——渐变文字、紫蓝色渐变、glassmorphism 等

---

## 5. novel-writing - 长篇小说写作工作流

**描述**: AI 辅助长篇小说写作工作流。覆盖从大纲 → 分场 → 初稿 → 审校的完整流水线，核心理念是**分层协作**，而不是让 AI 一次性「写完整章」。

**触发场景**:
- 写小说章节、开新章、下一章
- 规划场景（分场表）
- 人设管理、术语管理、伏笔追踪
- 审校打磨、一致性检查

**项目约定**:
```
项目根目录/          ← 启动时通过查找 大纲.md 定位
├── 大纲.md          ← 故事大纲（项目根目录标识）
├── 写作工具/        ← 人物卡、术语表、伏笔追踪、审校清单
├── 第XX章-xxx.md    ← 章节正文
└── ...
```

**四层流水线**:
1. **故事圣经**：人物卡、术语表、伏笔追踪，保证长篇设定一致
2. **章节规划**：读取大纲 → 输出场景分场表 → 等待用户确认
3. **初稿生成**：按章节类型选策略（爽点章一次性生成 / 过渡章逐段对话式 / 情感章先对话后描写 / 高潮章骨架+填充）
4. **审校打磨**：作者自查 → AI 润色 → 一致性审校（人物、设定、时间线、伏笔）

**常用指令**:
```
写第11章
帮我审一下第10章
冷读反馈
一致性检查
对比人物卡
```

---

## 6. pdf - PDF 处理

**描述**: PDF 文件处理，包括读取、提取文本/表格、合并、拆分、旋转、水印、创建、表单填充、加密/解密、OCR 等。

**触发场景**:
- 读取 PDF
- 提取文本/表格
- 合并/拆分 PDF
- 添加水印
- 创建 PDF
- PDF 表单
- OCR 扫描件

**核心工具**:
- pypdf：基础操作
- pdfplumber：文本和表格提取
- reportlab：创建 PDF
- pytesseract：OCR

---

## 7. pptx - PowerPoint 处理

**描述**: 创建、读取、编辑 PowerPoint 演示文稿 (.pptx 文件)。

**触发场景**:
- 创建幻灯片/演示文稿
- 读取或提取 pptx 内容
- 编辑现有演示文稿
- 使用模板

**核心工具**:
- pptxgenjs：从零创建
- markitdown：文本提取
- LibreOffice：格式转换

**设计要点**:
- 不要创建无聊的幻灯片——避免白底纯文字
- 选择与主题匹配的配色方案
- 每张幻灯片都需要视觉元素
- 使用图标、色块、图表提升视觉效果

---

## 8. refined-lifestyle-stock-selection - 精致生活选股

**描述**: 按「精致生活」主题，仅从 A 股与港股中筛选直接提升个人与家庭生活品质的终端品牌或服务平台，输出带评分与淘汰原因的候选清单。

**触发场景**:
- 「按精致生活策略选 A 股/港股」
- 筛选品质消费、新消费、悦己消费标的，不要美股
- 用「人-货-场」框架选消费股
- 找终端品牌，不找上游材料
- 按 GARP 纪律筛选消费成长股

**三条红线**:
- **零美股**：只覆盖 A 股与港股
- **零记忆数据**：每个数字必须有数据来源与截至日，取不到写 `N/A`
- **不构成投资建议**：不给目标价与买卖时点

**核心框架**:
- **人—货—场**：三维度扫描，任一维度组合权重 ≤40%
- **品牌壁垒 + 高复购 + GARP 估值纪律**（PEG ≤ 1.2 等门槛）
- **组合约束**：单票上限按风险偏好 10%/15%/20%，港股合计 ≤40%

**工作流程**: S0 确认参数 → S1 主题边界 → S2 市场过滤 → S3 人货场扫描 → S4 定量初筛 → S5 定性验证 → S6 估值纪律 → S7 组合构建

**核心文件**:
- `references/theme-boundary.md`：主题边界判定规则
- `references/screening-rubric.md`：硬性门槛与打分口径
- `scripts/screen.py`：门槛校验 + 评分 + 组合权重校验（无三方依赖）
- `examples/candidates.example.json`：输入字段示例（合成数据）

**使用方式**:
```bash
python3 scripts/screen.py gate      --input candidates.json
python3 scripts/screen.py score     --input candidates.json
python3 scripts/screen.py portfolio --input candidates.json --top 10 --risk balanced
```

---

## 9. shiji-jiucai-dynamic - 史诗级韭菜投资方法论

**描述**: 基于B站UP主"史诗级韭菜"的价值投资方法论，适用于港股烟蒂股筛选、高股息策略分析、央企国企投资配置、越跌越买操作策略。

**触发场景**:
- 询问股票估值方法
- 高股息投资
- 港股投资策略
- 价值投资分析
- PB/股息率筛选
- 央企国企配置

**核心内容**:
- **投资本质三问**：成本、回报、股息
- **核心指标**：PB < 0.5、股息率 > 6%、PE < 10
- **捡垃圾策略**：垃圾资产配垃圾价格 = 好投资
- **现金淹没市值**：寻找净现金接近或超过市值的标的

---

## 10. skill-creator - 技能创建工具

**描述**: 创建新技能、修改优化现有技能、测量技能性能。

**触发场景**:
- 从零创建技能
- 编辑或优化现有技能
- 运行评估测试技能
- 优化技能描述以提高触发准确性

**工作流程**:
1. 捕获意图：确定技能目标和触发场景
2. 访谈研究：了解边缘情况、输入输出格式
3. 编写 SKILL.md
4. 编写测试用例
5. 运行评估
6. 迭代改进
7. 描述优化
8. 打包交付

---

## 11. web-access - 联网操作

**描述**: 所有联网操作必须通过此 skill 处理，包括搜索、网页抓取、登录后操作等。

**触发场景**:
- 搜索信息
- 查看网页内容
- 访问需要登录的网站
- 操作网页界面
- 抓取社交媒体内容（小红书、微博、推特等）
- 读取动态渲染页面
- 需要真实浏览器环境的网络任务

**前置检查**:
```bash
node "${CLAUDE_SKILL_DIR}/scripts/check-deps.mjs"
```

**工具选择**:
| 场景 | 工具 |
|------|------|
| 搜索摘要 | WebSearch |
| URL 已知，提取特定信息 | WebFetch |
| 需要登录态/交互 | 浏览器 CDP |

---

## 12. xlsx - Excel 表格处理

**描述**: Excel 文件（.xlsx、.xlsm、.csv、.tsv）的读取、编辑、创建和格式化。

**触发场景**:
- 读取/分析 Excel 数据
- 创建财务模型
- 添加公式和格式化
- 数据清洗
- 表格转换

**核心工具**:
- pandas：数据分析
- openpyxl：公式和格式化

**规范要求**:
- 零公式错误
- 蓝字：硬编码输入
- 黑字：公式和计算
- 绿字：同工作表链接
- 红字：外部文件链接

---

## 技能速查表

| 技能名称 | 用途 | 触发关键词 |
|---------|------|----------|
| a-stock-final-form | A股筛选 | A股、选股、低PB高股息、银行板块 |
| darwin-skill | 技能优化 | 优化skill、skill评分、达尔文、darwin |
| docx | Word 文档 | Word、.docx、报告 |
| frontend-design | 前端设计 | 网页组件、UI、设计 |
| novel-writing | 小说写作 | 写小说、网文章节、码字、开新章 |
| pdf | PDF 处理 | PDF、.pdf |
| pptx | PPT 处理 | PPT、.pptx、幻灯片、演示 |
| refined-lifestyle-stock-selection | 精致生活选股 | 精致生活、品质消费、新消费、人-货-场、GARP |
| shiji-jiucai-dynamic | 港股价值投资 | 股票估值、高股息、港股、PB |
| skill-creator | 技能创建 | 创建技能、skill |
| web-access | 联网操作 | 搜索、网页抓取、浏览器 |
| xlsx | Excel 处理 | Excel、.xlsx、表格 |
