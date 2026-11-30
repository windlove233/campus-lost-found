# 第一阶段前端视觉升级报告

日期为 2026-11-30。基线为 GitHub 仓库 main 分支的 `62248cd`。本地工作目录原为空，本次先克隆仓库，再进行修改。

## 文件与职责

| 状态 | 文件 | 职责 |
| --- | --- | --- |
| 修改 | [templates/search.html](../../templates/search.html) | 首页主视觉、GET 搜索、三个功能介绍、图片结果卡片、无结果和错误状态。 |
| 修改 | [templates/publish.html](../../templates/publish.html) | 发布表单、原有错误、发布编号、拍摄时间和 GPS 记录状态。 |
| 新增 | [templates/base.html](../../templates/base.html) | 共享文档结构、品牌导航、当前页提示、键盘跳转入口和页脚。 |
| 新增 | [static/css/style.css](../../static/css/style.css) | 颜色、间距和圆角变量，以及按钮、输入框、卡片、焦点和响应式布局。 |
| 新增 | [static/brand.svg](../../static/brand.svg) | 导航品牌标识和浏览器标签页图标。 |
| 新增 | 本报告 | 记录交付文件、验证结果和待联调项。 |

## 完成情况

首页以浅蓝背景和蓝绿色插画突出搜索表单。结果卡片显示未经裁剪的物品照片、编号、拾取日期地点及保留四位小数的图文相似度。后端继续按余弦相似度排序并返回前三条。页面将丢失时间和地点表述为可补充、可对照的线索。

发布页沿用同一导航、色彩和控件样式，并保留原生文件选择器。搜索继续使用 GET 和 `q`、`lost_on`、`lost_area`。发布继续使用 POST、`multipart/form-data` 和 `photo`、`found_on`、`found_area`。页面地址、图片和静态资源由 Flask `url_for()` 生成。前端使用本地 CSS、SVG 和系统字体。

## 已验证

- Flask 测试客户端 5 项通过。运行原有 Flask 路由和 Jinja2 模板，使用临时测试替身隔离数据库、模型及写入服务。检查模板编译、带路径前缀的 URL、静态资源、搜索参数、三张图片和照片 404、搜索空状态和错误、发布错误、成功编号及 EXIF 显示。
- `python -B -m unittest discover -s tests -v` 的现有 EXIF 测试 4 项通过。
- Windows Edge 无头浏览器在 320、390、768、1440 px 下渲染首页、带图片结果的搜索页和发布页，未出现横向溢出。页面资源均来自本地 Flask。键盘跳转、GET 搜索和原生文件选择后的 multipart POST 通过。人工检查了桌面首页和手机尺寸发布页的截图。
- Git 检查覆盖已修改模板和新增文件。交付范围为 5 个前端文件和本报告。Flask/Python 后端、MySQL 表结构、Chinese-CLIP 算法和依赖清单均无 diff。改动留在本地工作树。

## 待验证

真实 MySQL 写入、真实 Chinese-CLIP 推理、完整应用断网演示及手机真机浏览器仍待环境联调。本轮已覆盖的前端路径未发现阻塞问题。
