# Temporal Migrate

Temporal schedule、namespace 和 Nexus endpoint 迁移工具，支持基于 JSON 格式的跨环境导出与导入（备份与恢复）。

## 命令行语法

```bash
uv run temporal-migrate <resource> <action> [options]
# 短别名: uv run tm <resource> <action> [options]
```

**可用资源 (Resources):**
* `schedule`：管理定时任务
* `namespace` (别名 `ns`)：管理命名空间
* `nexus`：管理 Nexus endpoints

**可用操作 (Actions):**
* `export`：从源集群导出配置到 JSON 文件
* `import`：从 JSON 文件导入配置到目标集群

---

## 使用示例

### 1. Namespace (命名空间)

```bash
# 导出所有 namespaces (写入 namespaces.json)
uv run temporal-migrate namespace export

# 从 JSON 文件导入/创建 namespaces
uv run temporal-migrate namespace import
```

### 2. Nexus Endpoints

```bash
# 导出所有 nexus endpoints (写入 nexus_endpoints.json)
uv run temporal-migrate nexus export

# 从 JSON 文件导入/创建 nexus endpoints
uv run temporal-migrate nexus import
```

### 3. Schedule (定时任务)

```bash
# 导出所有 namespace 的 schedules (按 namespace 生成独立文件)
uv run temporal-migrate schedule export

# 导出指定 namespace 的 schedules
uv run temporal-migrate schedule export --namespace apollo-collector

# 从文件导入所有 namespace 的 schedules
uv run temporal-migrate schedule import

# 从文件导入指定 namespace 的 schedules
uv run temporal-migrate schedule import --namespace apollo-collector
```

---

## 全局参数与配置

你可以通过全局参数覆盖默认配置：

```bash
# 指定特定的配置文件和输出目录
uv run temporal-migrate --config custom-config.toml --dir dist/staging schedule export
```

### 配置文件 (`config.toml`)

所有命令默认共享当前目录下的 `config.toml`。建议按照 **导出源 (source)** 和 **导入目标 (target)** 来划分集群配置：

```toml
[temporal.source]
# 执行 export 操作时使用的集群
address = "temporal.apollocollab.com"
tls = true

[temporal.target]
# 执行 import 操作时使用的集群
address = "localhost:7233"
tls = false

[output]
# 默认的 JSON 读写目录
dir = "dist/prod"
```
