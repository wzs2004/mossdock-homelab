# SSH 配置

- 本机检查时 `~/.ssh/config` 不存在，未生成主机清单。
- 私钥、`known_hosts`、`authorized_keys` 一律不复制、不备份。
- 新机手动 `ssh-keygen -t ed25519`，再按需把公钥加到 GitHub / 目标服务器；如需 config，按旧机手动重建。
- 参考：`docs/SECRETS.md` 说明凭据放在哪里；本仓库不保存任何私钥。
