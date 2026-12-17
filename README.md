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

从首页登录后返回搜索页。发布或查看个人记录时要求登录，登录成功后回到对应页面。搜索结果里的物品详情提供「返回搜索结果」，会带回原关键词、日期和地点。

首页「我丢了东西」进入搜索，「我捡到了东西」进入招领发布。没有搜索结果时，可以用当前描述、日期和地点发布寻物。

本地调试时，Flask 重启会要求重新登录。需要跨重启保留会话时，在启动 Flask 的环境中设置固定的随机密钥 `CAMPUS_SESSION_SECRET`。

## 招领与找回反馈

已有学生账号表后，使用管理员升级一次项目库，再启动 Flask。

```powershell
.\.venv\Scripts\python.exe .\setup_claims.py
.\.venv\Scripts\python.exe .\run_local.py
```

第一个脚本默认使用 MySQL `root`，会提示管理员密码。启动脚本使用应用账号 `campus_app`。升级会保留现有记录，补齐领取地点、找回反馈和「我的寻物」所需的字段与权限。以前执行过旧版脚本的数据库可再次运行。

用两个测试账号演示。账号 A 发布时可以填写已知的领取地点，例如物品已交到图书馆服务台。账号 B 找到实物后，从招领详情点击「确认我已找回」，并可在「我的招领与找回」查看自己的记录。详情只显示「有人反馈已找回」，物品仍可搜索。

发布者可在招领详情或「我的招领与找回」删除自己的招领，提交前需要确认。删除会从公开页面和寻物匹配中撤下招领及照片。数据库保留找回记录及其关联，照片文件保留在本机。

发布招领时页面提示上传和识别进度，成功后直接打开详情。提交失败时保留日期和地点，并在需要时提示重新选择照片。

## 我的寻物与站内线索

账号 A 登录后从首页「发布寻物」填写物品描述，可补充日期和地点。系统用已有招领确定初始最佳图文相似度。账号 B 发布新招领时，如果图文相似度高于配置门槛并严格超过此前最佳，「我的寻物」会显示「更匹配的新线索」。若此前没有候选，第一条超过门槛的招领会提醒。打开招领详情会将对应提醒记为已读。

寻物详情仍展示超过图文相似度门槛的所有候选。修改寻物描述会按已有招领重算最佳分。升级前已存在的寻物帖会在下一次发布招领时补齐基准。

「我的寻物」入口显示未读数，有未读线索的寻物帖排在前面。从招领详情可以返回原寻物帖继续查看线索。

账号 A 可以修改自己的寻物信息，找回后点击「我已找回，结束寻物」。关闭后在个人页面保留记录并停止显示新线索。拾取和领取地点分别在招领详情显示。

## 网页搜索结果数量

网页展示图文余弦相似度严格高于 `0.30` 的全部结果。这个默认值用于试用，可在启动前用 `CAMPUS_SEARCH_MIN_COSINE` 调整。比如在 PowerShell 输入：

```powershell
$env:CAMPUS_SEARCH_MIN_COSINE = "0.35"
.\.venv\Scripts\python.exe .\run_local.py
```

## 数据库课程演示

见 [独立课程库与 Workbench 演示步骤](course_db/README.md)。已有项目库需要更新时运行 setup_claims.py，再启动 run_local.py。课程演示可单独使用 course_demo.py。

发布招领时可以选填联系方式，所有已登录用户均可在招领详情中查看。发布者在详情页可以编辑地点、照片与联系方式，清空联系方式后保存即可取消展示。寻物详情提供永久删除和结束寻物两种操作。首页的校园统计列出在架招领、活跃寻物、累计反馈和拾取地点分布。
