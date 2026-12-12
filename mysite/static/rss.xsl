<?xml version="1.0" encoding="utf-8"?>
<xsl:stylesheet version="1.0"
                xmlns:xsl="http://www.w3.org/1999/XSL/Transform"
                xmlns:atom="http://www.w3.org/2005/Atom"
                xmlns:media="http://search.yahoo.com/mrss/">
  <xsl:output method="html" version="1.0" encoding="UTF-8" indent="yes"/>

  <xsl:template match="/">
    <html lang="ru">
      <head>
        <meta charset="utf-8"/>
        <meta name="viewport" content="width=device-width, initial-scale=1"/>
        <title><xsl:value-of select="/rss/channel/title"/> — RSS</title>
        <style>
          :root {
            color-scheme: light;
            --bg: #f8f6f2;
            --card: #ffffff;
            --text: #1f2421;
            --muted: #646b66;
            --accent: #b86b1b;
            --accent-soft: #fff4e6;
            --border: #e6dfd5;
          }
          * { box-sizing: border-box; }
          body {
            margin: 0;
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
            background: var(--bg);
            color: var(--text);
            line-height: 1.55;
          }
          .wrap {
            max-width: 920px;
            margin: 0 auto;
            padding: 28px 16px 48px;
          }
          .notice {
            background: var(--accent-soft);
            border: 1px solid #f2d5b3;
            border-radius: 12px;
            padding: 14px 18px;
            margin-bottom: 20px;
            font-size: 14px;
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            align-items: center;
            justify-content: space-between;
          }
          .notice code {
            background: #fff;
            padding: 3px 8px;
            border-radius: 6px;
            border: 1px solid #ecd5b8;
            font-size: 13px;
            word-break: break-all;
          }
          .header {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 16px;
            padding: 24px;
            margin-bottom: 24px;
            display: flex;
            gap: 18px;
            align-items: center;
          }
          .header img {
            width: 64px;
            height: 64px;
            object-fit: contain;
            border-radius: 10px;
            background: #fff;
            border: 1px solid var(--border);
            padding: 6px;
            flex-shrink: 0;
          }
          .header h1 {
            margin: 0 0 6px;
            font-size: 22px;
            line-height: 1.3;
          }
          .header p {
            margin: 0 0 10px;
            color: var(--muted);
            font-size: 14px;
          }
          .nav-links {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            font-size: 13px;
          }
          .nav-links a {
            color: var(--accent);
            text-decoration: none;
            font-weight: 600;
          }
          .nav-links a:hover { text-decoration: underline; }
          .items {
            display: grid;
            gap: 14px;
          }
          .item {
            background: var(--card);
            border: 1px solid var(--border);
            border-radius: 14px;
            padding: 18px 20px;
            display: flex;
            gap: 16px;
            align-items: flex-start;
          }
          .item-thumb {
            width: 112px;
            height: 84px;
            object-fit: cover;
            border-radius: 10px;
            flex-shrink: 0;
            background: #f1ede7;
          }
          .item-body { min-width: 0; flex: 1; }
          .item h2 {
            margin: 0 0 6px;
            font-size: 17px;
            line-height: 1.35;
          }
          .item h2 a {
            color: var(--text);
            text-decoration: none;
          }
          .item h2 a:hover { color: var(--accent); }
          .meta {
            display: flex;
            flex-wrap: wrap;
            gap: 8px;
            font-size: 12px;
            color: var(--muted);
            margin-bottom: 8px;
          }
          .tag {
            background: #f3efe9;
            color: #4f5450;
            padding: 2px 8px;
            border-radius: 999px;
          }
          .desc {
            margin: 0;
            font-size: 14px;
            color: #363c38;
          }
          .footer {
            margin-top: 28px;
            text-align: center;
            font-size: 13px;
            color: var(--muted);
          }
          @media (max-width: 600px) {
            .header, .item { flex-direction: column; }
            .item-thumb { width: 100%; height: 180px; }
          }
        </style>
      </head>
      <body>
        <div class="wrap">
          <div class="notice">
            <span><strong>RSS 2.0 лента.</strong> Скопируйте URL страницы в ваш RSS-ридер для подписки:</span>
            <code><xsl:value-of select="/rss/channel/atom:link[@rel='self']/@href"/></code>
          </div>

          <div class="header">
            <xsl:if test="/rss/channel/image/url">
              <img src="{/rss/channel/image/url}" alt="{/rss/channel/title}"/>
            </xsl:if>
            <div>
              <h1><xsl:value-of select="/rss/channel/title"/></h1>
              <p><xsl:value-of select="/rss/channel/description"/></p>
              <div class="nav-links">
                <a href="{/rss/channel/link}">На главную сайта</a>
                <a href="/rss/">Общая лента</a>
                <a href="/rss/news/">Новости</a>
                <a href="/rss/articles/">Статьи</a>
              </div>
            </div>
          </div>

          <div class="items">
            <xsl:for-each select="/rss/channel/item">
              <article class="item">
                <xsl:if test="media:thumbnail/@url">
                  <img class="item-thumb" src="{media:thumbnail/@url}" alt="{title}"/>
                </xsl:if>
                <div class="item-body">
                  <h2>
                    <a href="{link}"><xsl:value-of select="title"/></a>
                  </h2>
                  <div class="meta">
                    <span><xsl:value-of select="pubDate"/></span>
                    <xsl:for-each select="category">
                      <span class="tag"><xsl:value-of select="."/></span>
                    </xsl:for-each>
                  </div>
                  <p class="desc"><xsl:value-of select="description"/></p>
                </div>
              </article>
            </xsl:for-each>
          </div>

          <div class="footer">
            <xsl:value-of select="/rss/channel/copyright"/>
          </div>
        </div>
      </body>
    </html>
  </xsl:template>
</xsl:stylesheet>
