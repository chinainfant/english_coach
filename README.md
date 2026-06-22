# Language Coach · Demo Commands

## 1. 进入项目

```powershell
cd E:\PyProgram\2026\20260618_EvoMap_demo_liuhy\english_coach
```

## 2. 启动服务

```powershell
python coach_server.py
```

## 3. 打开 Demo

```powershell
start http://localhost:8095
```

## 4. 检查服务状态

```powershell
Invoke-RestMethod http://localhost:8095/api/status
```

## 5. 查看所有 Node 和经验包

```powershell
python inspect_nodes.py
```

## 6. 输出 JSON 格式统计

```powershell
python inspect_nodes.py --json
```

## 7. 预览可撤销的经验资产

```powershell
python cleanup_all.py
```

## 8. 撤销所有经验资产

```powershell
python cleanup_all.py --apply
```

确认时输入：

```text
REVOKE ALL EXPERIENCES
```

## 9. 非交互撤销所有经验资产

```powershell
python cleanup_all.py --apply --confirm "REVOKE ALL EXPERIENCES"
```

## 10. 撤销后复查

```powershell
python inspect_nodes.py
```

## 11. Python 语法检查

```powershell
python -m py_compile coach_server.py evomap_client.py inspect_nodes.py cleanup_all.py
```
