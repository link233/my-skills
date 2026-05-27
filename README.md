# Claude Code Skills 技能文档

本文档介绍本项目安装的所有 Skill 的作用和使用场景。

---

## 目录

1. [a-stock-final-form](#1-a-stock-final-form-a股最终投资形态筛选器) - A股最终投资形态筛选器
2. [docx](#2-docx-word-文档处理) - Word 文档处理
3. [frontend-design](#3-frontend-design-前端界面设计) - 前端界面设计
4. [pdf](#4-pdf-pdf-处理) - PDF 处理
5. [pptx](#5-pptx-powerpoint-处理) - PowerPoint 处理
6. [shiji-jiucai-dynamic](#6-shiji-jiucai-dynamic-史诗级韭菜投资方法论) - 港股价值投资
7. [skill-creator](#7-skill-creator-技能创建工具) - 技能创建工具
8. [web-access](#8-web-access-联网操作) - 联网操作
9. [xlsx](#9-xlsx-excel-表格处理) - Excel 表格处理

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

## 2. docx - Word 文档处理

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

## 3. frontend-design - 前端界面设计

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

## 4. pdf - PDF 处理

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

## 5. pptx - PowerPoint 处理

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

## 6. shiji-jiucai-dynamic - 史诗级韭菜投资方法论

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

## 7. skill-creator - 技能创建工具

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

## 8. web-access - 联网操作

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

## 9. xlsx - Excel 表格处理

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
| docx | Word 文档 | Word、.docx、报告 |
| frontend-design | 前端设计 | 网页组件、UI、设计 |
| pdf | PDF 处理 | PDF、.pdf |
| pptx | PPT 处理 | PPT、.pptx、幻灯片、演示 |
| shiji-jiucai-dynamic | 港股价值投资 | 股票估值、高股息、港股、PB |
| skill-creator | 技能创建 | 创建技能、skill |
| web-access | 联网操作 | 搜索、网页抓取、浏览器 |
| xlsx | Excel 处理 | Excel、.xlsx、表格 |