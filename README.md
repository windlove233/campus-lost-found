# Chinese-CLIP 本地检索

在项目目录打开 PowerShell，用中文描述搜索照片。

```powershell
.\.venv\Scripts\python.exe .\chinese_clip_search.py --query "一个黑色双肩包" --images ".\物品照片"
```

把 `--images` 改成你的照片目录。程序会在指定目录及其子目录中检索，按余弦相似度列出前三张照片的路径。照片直接放在项目目录中时，可用 `--images . --no-recursive` 只扫描当前这一层。默认自动选择 CUDA 或 CPU，可用 `--device cuda` 要求使用 NVIDIA 显卡。

## 首次安装

在 Windows x64 上准备 Python 3.13 和支持 CUDA 12.8 的 NVIDIA 驱动，运行以下命令安装依赖并下载模型。

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-chinese-clip.ps1
```

模型使用 [OFA-Sys Chinese-CLIP ViT-B/16](https://huggingface.co/OFA-Sys/chinese-clip-vit-base-patch16)，权重约 753 MB。依赖存放在 `.venv`，模型存放在 `models/chinese-clip-vit-base-patch16`。安装完成后，检索可离线运行。

## 学号登录与测试账号

使用已建立的 `campus_lost_found` 数据库和 `campus_app@localhost` 应用账号。在项目目录用 MySQL 管理账号运行一次初始化。默认使用 `root`，也可用 `--user` 指定具备建表、改表及授权权限的账号。密码在终端提示时输入。

```powershell
.\.venv\Scripts\python.exe .\setup_student_accounts.py
```

初始化新增学生账号表和招领发布人外键，保留旧招领记录，并导入学号 `9900000001` 至 `9900000010` 的测试账号。测试密码随机生成，保存在本机的 `data/student-accounts.local.json`。该文件已被 Git 忽略。数据库仅保存密码哈希，重复运行脚本会检查已有测试账号并保留已修改的昵称。

在项目目录使用下列命令启动。当前终端未设置 `CAMPUS_DB_PASSWORD` 时，会要求输入应用账号 `campus_app` 的密码，并在启动前检查账号表。密码输入过程不会回显。

```powershell
.\.venv\Scripts\python.exe .\run_local.py
```

访问 `/login` 登录，再到「我的账号」修改昵称。访客可浏览和搜索，发布招领须登录。招领页面显示发布人的昵称与账号编号，学号只在本人账号页显示。旧记录没有发布人信息时显示「未记录」。

本地调试时，Flask 重启会要求重新登录。需要跨重启保留会话时，在启动 Flask 的环境中设置固定的随机密钥 `CAMPUS_SESSION_SECRET`。

## 网页搜索结果数量

网页展示图文余弦相似度严格高于 `0.30` 的全部结果。这个默认值用于试用，可在启动前用 `CAMPUS_SEARCH_MIN_COSINE` 调整。比如在 PowerShell 输入：

```powershell
$env:CAMPUS_SEARCH_MIN_COSINE = "0.35"
.\.venv\Scripts\python.exe .\run_local.py
```
