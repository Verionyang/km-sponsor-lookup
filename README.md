# 荷兰 IND 认可担保人（KM签证雇主）查询网站

面向计划申请荷兰高技术移民（KM签证）的中国用户，整理IND官方公开的"认可担保人"名单，
并按月追踪"新增/被移除"的公司，帮助求职者判断目标雇主是否仍具备担保资格。

数据来源：[IND 官方公开名单](https://ind.nl/nl/openbaar-register-erkende-referenten/openbaar-register-arbeid)。
本项目与IND无隶属关系，仅做整理展示，请以IND官网最新公布为最终依据。

## 目录结构

```
scraper/fetch_ind_list.py   抓取IND名单，生成当月快照 + 和上月对比的变化明细
app/streamlit_app.py        网页（Streamlit）：免费搜索 + 会员专区（变化明细/导出）
data/snapshots/              每月一份公司名单快照（CSV）
data/diffs/                  每月新增/移除公司明细（CSV）
.github/workflows/           GitHub Actions：每月自动重新抓取
```

## 本地运行

1. 安装 Python（3.10+），去 [python.org/downloads](https://www.python.org/downloads/) 下载安装包，
   安装时记得勾选"Add python.exe to PATH"。
2. 安装依赖：
   ```bash
   pip install -r requirements.txt
   ```
3. 抓一次最新数据（可选，仓库里已经有种子数据）：
   ```bash
   python scraper/fetch_ind_list.py
   ```
4. 启动网页：
   ```bash
   python -m streamlit run app/streamlit_app.py
   ```
   会自动在浏览器打开 `http://localhost:8501`。（如果直接输入 `streamlit run ...` 提示找不到命令，
   就是Scripts目录没加进PATH，用 `python -m streamlit run ...` 这种写法总是有效。）

## 部署（免费）

用 [Streamlit Community Cloud](https://streamlit.io/cloud)：GitHub账号登录 → New app →
选这个仓库 → 主文件填 `app/streamlit_app.py` → Deploy，几分钟后拿到一个公开网址。

## 数据自动更新

`.github/workflows/monthly_refresh.yml` 会在每月2号自动重新抓取IND名单、算出变化、提交到仓库，
Streamlit Cloud的网页会自动用上最新数据，不需要手动操作。也可以在GitHub仓库的 Actions
页面手动点击 "Run workflow" 立即触发一次。

## 会员/付费（当前状态）

MVP阶段用一个演示兑换码（`DEMO2026`，见 `app/streamlit_app.py`）占位体验会员功能，
还没有接入真正的付费。等确认有人愿意付费后，再接入Stripe订阅校验替换掉这个演示码。
