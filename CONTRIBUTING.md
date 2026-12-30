# 四人协作指南

## 第一次加入

接受仓库邀请后，在空闲目录中克隆。以下以 C 为例，其他人把最后一行的分支名换成 [分工表](README.md) 中自己的分支。

```bash
git clone https://github.com/XIAO-L666/ip-packet-forwarding.git
cd ip-packet-forwarding
git switch feature/ipv4
```

## 每个任务怎样交接

1. 在 Issues 用任务模板登记编号、负责人、验收人和依赖。标题示例为 `[C01] 定义报文样例`。先查重，遇到阻塞就在原 Issue 说明缺少的输入。
2. 确认当前位于自己的功能分支且工作区干净。运行 `git pull --ff-only`，再运行 `git merge origin/dev` 同步已合入的修改。遇到跨模块冲突先与维护人核对。
3. 只暂存本次任务的文件。用 `git diff --cached` 检查内容，提交信息带任务编号，如 `C01: 添加 IPv4 报文样例`。运行测试后用 `git push` 推送。
4. 创建 PR，确认 **base 为 dev**，compare 为自己的分支。关联 Issue 并请进度表指定的验收人复现。通过后用合并提交保留分支历史，保留长期功能分支。合入 dev 后在 Issue 记录结果并手动关闭。
5. C 组织联调，通过后从 dev 向 main 发起发布 PR。避免直接推送 main 或 dev，避免强制推送共享分支。

## 接口与证据

- B 维护公共模型及路由判定，C 负责报文处理和 TTL 更新。D 封装服务，A 根据后端事件展示。变更公共字段时同步提交 JSON 示例、单位和测试，并请使用方核对。
- 共享样例放在 cases，测试放在 tests，接口说明与验收记录放在 docs。可用 `python -m unittest discover -s tests -v` 运行标准库测试。发现 0 项时请标记为未测试。
- 记录输入、预期、实测和差异。仓库公开，提交前检查文件及截图，移除密钥、个人信息和真实网络标识。原始抓包留在本地，只共享经核对的脱敏证据。
