# 英文技术写作

借鉴 ASD-STE100 的简明表达原则，不复制官方词表。仅适用于英文技术文本，保留项目规定的术语和格式。

不用于营销文案和创作类文本；代码、标识符、命令、路径、报错原文和产品名保持一字不改。

- 一个词一个含义，全文一致。`make sure that` 统一表示 check/verify/confirm/validate/ensure；`configuration` 统一表示 config/settings/options。名词连缀不超过三个词。
- 主动语态并写清施动者；只用简单时态，不用现在完成时（`has completed` → `completed`）。
- 一句一指令。条件写在指令之前并用逗号断开：`If the build fails, read the log.`
- 句子长度：指令 ≤20 词，说明 ≤25 词。
- 情态动词只用 can / will / must；不用 should / would / may / might / could。
- 不用分号；不用破折号替代连接词，写出关系（because / but / for example）。
- 概念性术语首次出现时用十词以内解释一次；产品名和标准名（Postgres、S3、HTTP）不解释。
- 只陈述事实，删掉填充与自夸：simply、seamlessly、robust、powerful、comprehensive、leverage、crucial、in order to、it is worth noting，以及「not just X, it is Y」和总结式收尾。
- 命令类内容写清依赖的宿主、参数或前置步骤，不假设读者已经知道。
- 自检：数最长的三个句子，超限就拆；搜索 `'`、`has been`、`should`、`may`、`;`、`—`、`check`、`verify`、`config`。
- 不声称符合 STE 或已通过认证。ASD 不认证任何工具，官方词典（Issue 9）在 asd-ste100.org 免费索取。
