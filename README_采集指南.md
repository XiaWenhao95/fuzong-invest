# 福总视频链接采集指南

## 最快方案：浏览器 Console 一键采集（推荐，零安装）

### 步骤

1. **Chrome / Edge 打开福总主页**，登录抖音：
   ```
   https://www.douyin.com/user/MS4wLjABAAAAtMbrLdV2Zk-ATVxn98zg3bnur76IEWbK43UzDgHmwC8
   ```

2. **按 F12 打开开发者工具** → 点击 **Console** 标签

3. **粘贴以下代码** → 按 Enter 执行：

```javascript
(async () => {
  const links = new Set();
  const MAX_SCROLL = 200;
  let noNew = 0;

  console.log('开始滚动采集...');

  for (let i = 0; i < MAX_SCROLL; i++) {
    // 抓取当前页面的视频链接
    document.querySelectorAll('a[href*="/video/"]').forEach(a => {
      const match = a.href.match(/(\/video\/\d+)/);
      if (match) {
        links.add('https://www.douyin.com' + match[1]);
      }
    });

    const before = links.size;

    // 向下滚动
    window.scrollBy(0, 800);
    await new Promise(r => setTimeout(r, 2000));

    if (links.size === before) {
      noNew++;
      if (noNew >= 8) break;
    } else {
      noNew = 0;
      console.log(`已采集: ${links.size} 条`);
    }
  }

  // 输出结果
  const arr = [...links];
  console.log(`\n===== 采集完成，共 ${arr.length} 条 =====`);

  // 方式1：复制到剪贴板
  const text = arr.join('\n');
  await navigator.clipboard.writeText(text);
  console.log('✓ 已复制到剪贴板！粘贴到 C:\\work\\fuzong\\video_links.txt');

  // 方式2：自动下载文件
  const blob = new Blob([text], {type: 'text/plain'});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'video_links.txt';
  a.click();
  console.log('✓ 已触发下载 video_links.txt，移动到 C:\\work\\fuzong\\');
})();
```

4. **等待脚本自动滚动采集**（约 5-10 分钟）
   - 控制台会显示 `已采集: XX 条`
   - 自动停止后，链接已复制到剪贴板，同时触发了文件下载

5. **保存链接文件**：
   - 将下载的 `video_links.txt` 移动到 `C:\work\fuzong\`
   - 或者新建文本文件，粘贴剪贴板内容保存为 `C:\work\fuzong\video_links.txt`

---

## 备选方案：手动逐条复制

如果上面的脚本不行（比如抖音限制），在福总主页：

1. 点击每个视频
2. 点分享 → 复制链接
3. 逐条粘贴到 `C:\work\fuzong\video_links.txt`
4. 145 条可能耗时 20-30 分钟

---

完成后告诉我，我继续批量下载+转写。
