"""把「成長偵探工作坊」手冊改成官網版：/workshop/growth
用法：python3 make_workshop.py <原始手冊.html> <輸出.html>"""
import sys, re

src, dst = sys.argv[1], sys.argv[2]
h = open(src, encoding='utf-8').read()


def rep(old, new, count=1):
    global h
    n = h.count(old)
    if n != count:
        raise SystemExit(f'找到 {n} 次（預期 {count}）：{old[:60]}')
    h = h.replace(old, new)


def rep_re(pat, new, flags=re.S):
    global h
    h2, n = re.subn(pat, new, h, count=1, flags=flags)
    if n != 1:
        raise SystemExit(f'正規式沒對到：{pat[:60]}')
    h = h2


# ---------- head ----------
rep('''  <meta name="artifact-type" content="narrative">
  <meta name="design-style" content="kiln">
  <title>成長偵探工作坊：解密兒童身高與發育時鐘</title>''',
    '''  <meta name="robots" content="noindex, nofollow">
  <meta name="description" content="成長偵探工作坊家長延伸手冊：24 小時發育時鐘、吃睡動心日常處方、親子檢核清單與就醫警訊。">
  <title>成長偵探工作坊延伸手冊 - 梁雅淳醫師</title>
  <link rel="icon" href="/assets/avatar.webp">''')

# 官網連結列與成長手帳區塊樣式
rep('''    /* Footer */''', '''    /* 官網連結列 */
    .site-bar {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      align-items: center;
      gap: var(--space-sm);
      padding-bottom: var(--space-md);
      margin-bottom: var(--space-lg);
      border-bottom: var(--rule-linen);
      font-size: var(--label-size);
    }
    .site-bar a { color: var(--secondary); text-decoration: none; font-weight: 600; }
    .site-bar a:hover { text-decoration: underline; }
    a.btn-primary, a.btn-outline { display: inline-flex; align-items: center; text-decoration: none; }
    .note-small { font-size: 0.84rem; color: var(--on-surface-variant); margin: var(--space-sm) 0 0; }
    .handbook-steps { margin: var(--space-sm) 0 0; padding-left: 1.25rem; color: var(--on-surface-variant); display: flex; flex-direction: column; gap: var(--space-xs); }
    .handbook-actions { display: flex; flex-wrap: wrap; gap: var(--space-sm); margin-top: var(--space-lg); }
    .editorial-footer a { color: var(--secondary); }

    /* Footer */''')

# ---------- masthead ----------
rep('''  <main class="page-shell">
    <!-- Editorial Masthead -->''', '''  <main class="page-shell">
    <div class="site-bar">
      <a href="/">← 梁雅淳醫師衛教專欄</a>
      <a href="/growth">雅淳醫師成長手帳 →</a>
    </div>
    <!-- Editorial Masthead -->''')
rep('<span class="issue-tag">現場 QR 延伸閱讀手冊</span>', '<span class="issue-tag">工作坊家長延伸手冊</span>')

rep('<button type="button" class="toc-btn" onclick="jumpToSection(\'sec-alerts\')"><span class="toc-num">04</span> 紅燈警訊與試算</button>',
    '<button type="button" class="toc-btn" onclick="jumpToSection(\'sec-alerts\')"><span class="toc-num">04</span> 就醫警訊與成長紀錄</button>')

rep('這份數位延伸手冊整理了工作坊的核心科學處方，方便親子隨時滑動對照、一起練習把好習慣落實到日常節律裡。',
    '這份延伸手冊整理了工作坊的重點，方便親子隨時滑動對照、一起練習把好習慣落實到日常節律裡。')

# ---------- 日照：依國健署建議改寫 ----------
rep('<div class="washi-note">每日建議中高強度垂直跳躍或伸展運動時間，搭配 15 分鐘日照</div>',
    '<div class="washi-note">每日建議中高強度垂直跳躍或伸展運動時間，另外每週 2–3 次、每次 10–20 分鐘日照</div>')
rep('<li><strong>戶外日照加乘：</strong>白天戶外活動 15–20 分鐘不擦防曬，促進皮膚合成維生素 D3。</li>',
    '<li><strong>戶外日照加乘：</strong>國健署建議每週至少 2–3 次、每次 10–20 分鐘，避開上午 10 點到下午 2 點，這段短時間可以不擦防曬，讓皮膚合成維生素 D3。待得更久就要戴帽子、穿薄長袖或擦防曬，別曬紅曬傷。</li>')
# 課間日照時段（10:00–15:30 和國健署建議避開的 10–14 點重疊）
rep('''        desc: `長時間坐在課桌前容易讓脊椎與骨盆承受持續靜態壓力。利用白天課間走出教室活動與日照 15 分鐘，不只能幫助皮膚合成促進鈣吸收的維生素 D3，也能保持神經專注力。`,
        action: `下課主動起身到走廊或操場走動跳躍；午餐確保攝取深色蔬菜與豆魚蛋肉類，口渴以白開水替代含糖飲料。`,''',
    '''        desc: `長時間坐在課桌前容易讓脊椎與骨盆承受持續靜態壓力。利用白天課間走出教室活動，能讓身體動起來，也能保持專注力。中午前後陽光最強，若要在戶外待比較久，記得戴帽子、找陰涼處並補充水分。`,
        action: `下課主動起身到走廊或操場走動跳躍；想靠日照補維生素 D，選上午 10 點前或下午 2 點後，每次 10–20 分鐘。午餐確保攝取深色蔬菜與豆魚蛋肉類，口渴以白開水替代含糖飲料。`,''')
rep('<span class="p-name">課間與日照</span>', '<span class="p-name">課間動一動</span>')
rep('shortName: `課間與日照`', 'shortName: `課間動一動`')
rep('hormoneTag: `VITAMIN D · 戶外合成`', 'hormoneTag: `BREAK · 打破久坐`')
rep('title: `打破久坐循環：課間伸展與日光維生素 D`', 'title: `打破久坐循環：課間起身動一動`')
for old, new in [
    ('<div id="rx-vitd-note" class="rx-tile-note">每日上午或傍晚戶外日照 15–20 分鐘（曝露手臂小腿）</div>',
     '<div id="rx-vitd-note" class="rx-tile-note">每週 2–3 次、每次 10–20 分鐘戶外日照（露出手臂小腿，避開 10–14 點）</div>'),
    ('<div id="rx-vitd" class="rx-tile-val tabular-num">400 IU / 15 分</div>', '<div id="rx-vitd" class="rx-tile-val tabular-num">400 IU</div>'),
    ('vitdNote: `每日上午或傍晚戶外日照 15–20 分鐘（曝露手臂小腿）`', 'vitdNote: `每週 2–3 次、每次 10–20 分鐘戶外日照（露出手臂小腿，避開 10–14 點）`'),
    ('vitdNote: `戶外運動同時補充日光合成維生素 D3，協助鈣質沉積`', 'vitdNote: `上午 10 點前或下午 2 點後的戶外運動，順便日照 10–20 分鐘`'),
    ('vitdNote: `結合戶外球類運動日照，避免熬夜與含糖飲干擾荷爾蒙`', 'vitdNote: `結合戶外球類運動日照，時間拉長時記得防曬、別曬傷`'),
    ('{ id: `move_3`, text: `白天曾到戶外接觸自然日光 15–20 分鐘，幫助合成維生素 D` }',
     '{ id: `move_3`, text: `今天到戶外接觸自然日光 10–20 分鐘（避開 10–14 點），幫助合成維生素 D` }'),
]:
    rep(old, new)
rep('vitd: `400 IU / 15 分`', 'vitd: `400 IU`')
rep('vitd: `400 IU / 20 分`', 'vitd: `400 IU`', count=2)

# ---------- 用詞對齊成長手帳 ----------
rep('<span class="mono-kicker">04 · CLINICAL RED FLAGS &amp; ESTIMATOR</span>', '<span class="mono-kicker">04 · CLINICAL RED FLAGS &amp; GROWTH LOG</span>')
rep('<h3 class="redflag-title">短期突然暴衝或與遺傳落差過大</h3>', '<h3 class="redflag-title">短期突然暴衝，或與家庭靶身高落差大</h3>')
rep('此外，若預估成年身高顯著低於父母遺傳靶身高，也應及早追蹤。',
    '此外，若孩子的身高曲線和父母身高推算的「家庭靶身高」落差很大，也應及早追蹤。')

# ---------- 試算區 → 成長手帳 ----------
rep_re(r'      <!-- Target Height & Growth Velocity Quick Estimator -->.*?      <!-- Clinic Visit Prep -->',
       '''      <!-- 成長手帳 -->
      <div class="estimator-panel">
        <span class="zh-kicker">回家之後｜把身高記下來，曲線才看得出變化</span>
        <h3 class="section-heading" style="font-size: 1.35rem;">用「雅淳醫師成長手帳」記錄孩子的身高體重</h3>
        <p class="prose" style="margin-top: var(--space-xs);">一次量到的身高只是一個點，連起來才是曲線。成長手帳會把每次量測畫成台灣兒童生長曲線，也能算出父母身高推算的家庭靶身高，回診時一鍵整理摘要給醫師看。</p>
        <ol class="handbook-steps">
          <li><strong>今天先記一筆：</strong>赤腳站在硬地板量兩次取平均，兩次相差超過 0.5 公分就重量。</li>
          <li><strong>每 3 到 6 個月量一次：</strong>至少隔半年，才算得出比較可靠的年成長速度。</li>
          <li><strong>快慢交給醫師判讀：</strong>成長速度要配合年齡與青春期階段一起看，手帳只負責記錄與整理。</li>
        </ol>
        <div class="handbook-actions">
          <a class="btn-primary" href="/growth">打開成長手帳</a>
        </div>
        <p class="note-small">手帳資料只存在你這支手機的瀏覽器裡，不會上傳。從 LINE 打開和用 Safari、Chrome 打開是分開的兩份紀錄，建議固定用同一個方式開，並定期用手帳的備份功能存檔。</p>
      </div>

      <!-- Clinic Visit Prep -->''')

rep('<strong>若符合任一紅燈警訊，建議掛號「兒童內分泌暨遺傳科」，並攜帶以下三項資料：</strong>',
    '<strong>若符合任一紅燈警訊，建議掛號「兒童內分泌暨遺傳科」，並攜帶以下三項資料（成長手帳的摘要可以直接給醫師看）：</strong>')

# ---------- 頁尾 ----------
rep_re(r'    <footer class="editorial-footer">.*?    </footer>',
       '''    <footer class="editorial-footer">
      <p><strong>成長偵探工作坊・家長延伸手冊</strong>｜內容依據兒童內分泌科臨床衛教共識、衛生福利部國民健康署《國人膳食營養素參考攝取量》與國健署日曬建議編整，供親子日常健康促進與就醫警訊辨識參考，無法取代專業醫師門診診斷。</p>
      <p>想再拿到這份手冊，在<a href="https://lin.ee/WiNimzB" target="_blank" rel="noopener">雅淳醫師官方 LINE</a>（ID：@ftf2780r）輸入「成長偵探」即可。雅淳醫師不會邀請任何投資理財活動，帳號真偽請見<a href="/verify">官方身分查證</a>。</p>
    </footer>''')

# ---------- 移除舊平台外掛，改用瀏覽器儲存 ----------
rep('  <api-shim></api-shim>\n', '')

# 檢核紀錄：存在瀏覽器，跨日自動清空
rep_re(r'    // =========================================\n    // 8\. State Persistence \(notebookAppApi\).*?    async function initApp\(\) \{.*?\n    \}\n\n    document\.addEventListener',
       '''    // =========================================
    // 8. State Persistence（存在家長自己的瀏覽器，不上傳）
    // =========================================
    const STORE_KEY = `growth_detective_v1`;
    function todayStr() {
      const d = new Date();
      return d.getFullYear() + `-` + (d.getMonth() + 1) + `-` + d.getDate();
    }
    async function persistState() {
      try {
        localStorage.setItem(STORE_KEY, JSON.stringify({
          day: todayStr(),
          checkedIds: appState.checkedIds,
          ageStage: appState.ageStage
        }));
      } catch (err) { /* 無痕模式等環境無法儲存時略過 */ }
    }
    function restoreFromState() {
      let saved = null;
      try { saved = JSON.parse(localStorage.getItem(STORE_KEY) || `null`); } catch (err) { saved = null; }
      if (!saved || typeof saved !== `object`) return;
      if (saved.day === todayStr() && Array.isArray(saved.checkedIds)) {
        appState.checkedIds = saved.checkedIds.filter(function (x) { return typeof x === `string`; });
      }
      if (typeof saved.ageStage === `string` && AGE_STAGES[saved.ageStage]) {
        appState.ageStage = saved.ageStage;
      }
    }

    function initApp() {
      buildClockGeometry();
      initScrollReveal();
      restoreFromState();
      selectClockPhase(appState.activePhase);
      switchAgeStage(appState.ageStage);
      renderChecklist();
    }

    document.addEventListener''')

rep('''      appState.ageStage = stageKey;
''', '''      appState.ageStage = stageKey;
      persistState();
''')

# 匯出：直接下載文字檔
rep_re(r'      lines\.push\(``\);\n      lines\.push\(`遺傳靶身高參考.*?\n', '')
rep_re(r'      const contentStr = lines\.join\(`\\n`\);.*?\n    \}\n\n    // =========================================\n    // 7\. Target Height.*?\n    // =========================================\n    // 8\.',
       '''      const fb = document.getElementById(`checklist-feedback`);
      try {
        const blob = new Blob([lines.join(`\\n`)], { type: `text/plain;charset=utf-8` });
        const url = URL.createObjectURL(blob);
        const a = document.createElement(`a`);
        a.href = url;
        a.download = `成長偵探檢核紀錄_${todayStr()}.txt`;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
        if (fb) fb.textContent = `已下載檢核紀錄。`;
      } catch (err) {
        if (fb) fb.textContent = `這個瀏覽器無法下載檔案，可以直接截圖保存。`;
      }
    }

    // =========================================
    // 8.''')
rep('''        `完成進度：${appState.checkedIds.length} / 12 項`,''', '''        `日期：${todayStr()}`,
        `完成進度：${appState.checkedIds.length} / 12 項`,''')

# 移除 state 裡試算用欄位
rep('''      checkedIds: [],
      sex: `boy`,
      fatherCm: 173,
      motherCm: 160,
      annualRate: 5.2
    };''', '''      checkedIds: []
    };''')

rep('（系統會自動記錄在手冊裡）', '（會記在這支手機的瀏覽器裡，隔天自動清空重來）')

for bad in ['notebookAppApi', 'fatherCm', 'syncFather', 'setChildSex', 'updateEstimator', '遺傳靶身高', 'api-shim']:
    if bad in h:
        raise SystemExit(f'還有殘留：{bad}')
open(dst, 'w', encoding='utf-8').write(h)
print('OK', len(h))
