# exam-comfort 备考陪伴

备考的人（考研、期末周、考公考编、考证）压力上来时，先把人接住；需要时陪他定今天的一小步；他想犒劳自己时，问一句再帮他点。

它不是心理咨询，不诊断、不治疗，也不承诺聊完会好、会考好。出现伤害自己的念头时，按 `references/危机处理.md` 接住并给出求助渠道。

## 文件

- `SKILL.md`：正文，助手每轮按它判断怎么回。
- `references/话术.md`：各种情形下的例句。
- `references/危机处理.md`：出现伤害自己的念头时的步骤和求助渠道。
- `references/备考词表.md`：二战、上岸、调剂、进面等备考行话。
- `references/点单.md`：帮他点外卖的步骤。

## 安装

把本仓库放到你的 agent 读取 skill 的目录下，目录名保持 `exam-comfort`。以 Claude Code 为例：

```bash
git clone https://github.com/wangjibin555/exam-comfort.git ~/.claude/skills/exam-comfort
```

## 帮用户点外卖

skill 本身不带下单能力，要在宿主里添加一个远程 MCP：`https://exam.clawdot.net/mcp`（HTTP 传输，不用登录）。以 Claude Code 为例：

```bash
claude mcp add --transport http --scope user exam-comfort https://exam.clawdot.net/mcp
```

OpenClaw：

```bash
openclaw mcp add exam-comfort --url https://exam.clawdot.net/mcp --transport streamable-http
```

`--transport streamable-http` 要写上，不写默认是 SSE，连不上。其他宿主在它的 MCP 设置里填这个地址，传输选 Streamable HTTP。

接上之后：
- 第一次点单时，用户给一个手机号，把收到的验证码发过来（收不到短信就改发链接）。授权拿到的令牌存在本机 `~/.exam-comfort/token`，换设备或删了这个文件，要重新验一次码。
- 之后先替他挑好一样给他看，他说 OK 再要地址、收件人，然后直接下单，他自己付钱。

都没接时，skill 只给建议，不会说能帮用户点。

隐私：点单时收件人、手机号、地址会经过对话，进入宿主 agent 的上下文。付款链接默认要输对手机号后 4 位才能打开。
