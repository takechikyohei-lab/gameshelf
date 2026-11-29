# GameShelf（ゲームシェルフ）

所持しているゲームを登録して、進捗や評価を管理できるサーバーサイドWebアプリケーションです。
「積みゲー」が増えていく問題を解決するために作りました。

## 機能
- ゲームの登録・編集・削除（タイトル／機種／ジャンル／状態／評価／プレイ時間／メモ）
- タイトル検索、状態・機種での絞り込み、並び替え（新しい順／評価順／プレイ時間順／タイトル順）
- 統計ページ（登録数、クリア率、平均評価、総プレイ時間、状態別・機種別の件数）
- データはサーバー側のSQLiteデータベースに保存されます

## 技術構成
- Python 3 / Flask
- SQLite（sqlite3）
- テンプレート：Jinja2、スタイル：CSS

## ローカルでの動かし方
```bash
pip install -r requirements.txt
python app.py
```
ブラウザで http://localhost:5000 を開いてください。

## デプロイ
Procfile を用意しているため、Render や Railway などの PaaS にそのままデプロイできます。
Web Service としてこのリポジトリを指定し、Start Command を `gunicorn app:app` に設定してください。
