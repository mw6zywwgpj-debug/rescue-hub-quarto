# Liu Ayi Rescue Shelter Portal — Quarto starter

An editable Quarto website with a left sidebar, seven content sections plus a future animal-archive page, and no required photos. Nothing in this starter represents verified donation totals or actual medical and shelter records.

这是可编辑的 Quarto 网站模板。当前所有未核实信息均保留为“待补充”，没有虚构照片或数据。

## 1. Preview locally / 本地预览

If Quarto is already installed (as in your previous portfolio), open Terminal in this folder and run:

如果之前已装好 Quarto，在项目文件夹的 Terminal 中运行：

```bash
quarto preview
```

If the command is unavailable, install Quarto from https://quarto.org/docs/download/ . Python is NOT required to preview the starter pages.

如果找不到 `quarto` 命令，先安装 Quarto。只预览这些文字页面不需要运行 Python。

## 2. Edit pages / 修改页面

Open any `.qmd` file in a text editor. Write directly in Chinese. The left sidebar is defined in `_quarto.yml`. The visual style is in `styles.css`.

使用文本编辑器修改 `.qmd` 页面。左侧目录位于 `_quarto.yml`，颜色与版式位于 `styles.css`。

- `index.qmd`: About the shelter / 救助站首页
- `donations.qmd`: Donations and methodology / 善款公示与说明
- `spending.qmd`: Fund allocation / 善款用途和支出
- `supplies.qmd`: Food and supplies / 狗粮与物资
- `medical.qmd`: Veterinary care / 医疗救助
- `help.qmd`: Donation channels / 捐款渠道
- `updates.qmd`: Latest updates / 最新动态
- `future-updates.qmd`: Future photos and animal profiles / 后续更新与动物档案

## 3. Optional Excel import / 可选 Excel 导入

The public donation page displays a clear placeholder until you provide your Excel workbook. You can build and publish the site WITHOUT Excel.

在您导入 Excel 之前，善款页会显示“待公布”。不需要先整理 Excel 才能发布测试网站。

If you later want to create donation summaries, use your existing workbook where each sheet represents a WeChat group. Place a copy in `private_data/donations.xlsx`. The optional script scans the first 15 rows for headers `捐款人`, `捐款金额`, `捐款日期`, `备注`, `平台` (it only requires `捐款金额`).

之后需要生成善款明细时，将 Excel 放进 `private_data/donations.xlsx`，每个 Sheet 为一个群。脚本会在前15行查找字段名称，至少需要 `捐款金额`。

```bash
python3 -m pip install openpyxl
python3 scripts/build_donations.py
quarto preview
```

The script creates a reviewed-public-format snapshot in `_generated/donation_overview.qmd` and pages in `details/`. It **masks donor names by default**. It labels the figures as recorded amounts, NOT audited account balances. Examine the generated files before publishing, including any accidental private data in free-text notes. Re-running replaces generated detail pages.

脚本默认隐藏捐款人昵称。生成的金额只是“已整理记录”，不能自动视作完整、已核验的账户流水。**发布前一定人工检查生成的文件，尤其是备注列可能包含的个人信息。**

## 4. Create and connect a new GitHub repository / 创建仓库

Create an empty public repository named `rescue-hub` at https://github.com/new . On your MacBook, from the project directory:

先在 GitHub 新建名为 `rescue-hub` 的公开仓库，然后在项目文件夹里运行：

```bash
git init
git add .
git commit -m "Initial rescue portal"
git branch -M main
git remote add origin https://github.com/mw6zywwgpj-debug/rescue-hub.git
git push -u origin main
```

GitHub may ask you to authenticate through your existing credentials or credential manager. Confirm `git status` does not include Excel files or private screenshots before committing.

GitHub 可能要求账号验证。上传前确认 `git status` 没有原始 Excel 或私人截图。

## 5. Publish / 发布网站

```bash
quarto publish gh-pages
```

Follow the prompts. On the first project-site publish, Quarto normally configures the `gh-pages` branch. Check the repository’s Settings → Pages if the site does not appear.

首次发布按提示操作。若发布后网站未出现，查看仓库 Settings → Pages。

Expected public address once published:

发布成功后的预期网址：

https://mw6zywwgpj-debug.github.io/rescue-hub/

This URL is not live until you create the repository and publish it. Opening it in mainland China remains subject to local network availability.

该网址在您创建仓库并发布之前不会生效。大陆访问情况仍需要实际网络测试。

## 6. Publish updates / 更新网站

Edit `.qmd` pages or your private Excel workbook, regenerate the donation snapshot if needed, and republish:

修改页面或 Excel 后，如需更新善款统计，运行：

```bash
python3 scripts/build_donations.py  # only if updating Excel figures
quarto publish gh-pages
```

Official documentation:
- https://quarto.org/docs/websites/website-navigation.html
- https://quarto.org/docs/publishing/github-pages.html
