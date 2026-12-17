# 数据库课程现场演示

## 本机已有项目

本机已有项目使用 campus_lost_found 和 run_local.py。更新代码后重启 Flask。若在另一台已有旧库的机器升级，先以管理员运行 setup_claims.py，补充联系方式、索引和列权限。不要直接在已有库运行课程建库脚本。

## 从提交包首次安装

在解压后的项目根目录打开 PowerShell。使用 Windows、Python 3.13 和 MySQL 8.0.46。准备好本机 MySQL 管理员密码。以下命令供新环境依次执行。

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup-chinese-clip.ps1 -ModelOnly
.\.venv\Scripts\python.exe .\course_db\install.py
.\.venv\Scripts\python.exe .\course_demo.py
~~~

首次安装需要联网。模型权重约 753 MB，未放入提交包。已有模型时可直接把 models/chinese-clip-vit-base-patch16 文件夹复制到同一位置，跳过下载。依赖和模型准备好后可以离线演示。

install.py 只需执行一次，会依次运行 init.sql 和 grants.sql，随后新增两名演示学生。请在投屏之前保存程序输出的三个随机密码。第一个属于 MySQL 用户 campus_course_app，供 course_demo.py 启动时输入。另两个属于网页版的 880001 和 880002。输入数据库密码时终端不回显。初始化脚本会在课程库已存在时停止，不会覆盖已有数据库。889999 为不可登录的 SQL 示例行。

之后只需启动 MySQL 并运行 course_demo.py。浏览器访问 http://127.0.0.1:5000 。课程版使用 campus_course_demo 和 uploads/course，独立于原项目。两个入口使用同一端口，切换前在旧终端按 Ctrl+C。

## 现场演示顺序

1. 在普通和隐私窗口分别登录小周 880001、小林 880002。先用小周发布“白色蓝牙耳机”，地点填“西区”。
2. 在 Workbench 打开 course_db/demo.sql，按段执行。设置一次 @rid，运行按编号查询。修改地点为“西区网球场”后重跑查询，比较编号和地点。若演示原项目库，替换开头的库名及筛选学号。
3. 小林在 course_db/photos 中按 bag.jpg、keys.jpg、earbuds.jpg 顺序上传演示图片，前两件地点填图书馆，第三件填西区网球场。在耳机招领详情点击编辑招领，填写领取地点和虚构联系方式。访客只能看到登录入口。
4. 小周打开“我的寻物”，查看对应线索，比较提醒表 read_at 的变化。模拟拿回实物后反馈找回，先保留寻物。查看首页的校园统计，在 Workbench 按地点分组对照。
5. 小周在寻物详情点击删除寻物，二次确认后用原 @rid 核对寻物和提醒。小林撤下自己发布的招领，检查 deleted_at 和反馈记录。
6. 重复演示时，已有图片可能已占据最佳位置，同分不会再次提醒。现场以实际编号和数据为准。仅删除为演示创建的记录。

## 交付材料

答辩 PPT 带演讲备注。报告包含界面截图、E-R 图和验证记录。数据字典列出全部字段与约束。演示图均为示例素材，未使用真实学生的照片或联系方式。
