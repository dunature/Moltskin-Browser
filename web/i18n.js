/* Moltskin Control Panel Multi-Language Engine (zh-CN / en / ja / es)
 * Strictly UI-only (stored in panel localStorage); never touches browser
 * profile fingerprint settings, --moltskin-locale, or proxy regions.
 */
(function () {
  "use strict";

  const STORAGE_KEY = "moltskin_ui_lang";
  const SUPPORTED = [
    { code: "zh-CN", label: "简体中文", short: "中文" },
    { code: "en", label: "English", short: "EN" },
    { code: "ja", label: "日本語", short: "日本語" },
    { code: "es", label: "Español", short: "ES" },
    { code: "pt", label: "Português", short: "PT" },
    { code: "fr", label: "Français", short: "FR" },
  ];
  const SUPPORTED_CODES = new Set(SUPPORTED.map((x) => x.code));

  // Exact-match UI dictionary: Chinese source -> [en, ja, es]
  const DICT = {
    // Navigation & Sidebar
    "工作空间": ["Workspace", "ワークスペース", "Espacio de trabajo"],
    "自动化与系统": ["Automation & System", "自動化・システム", "Automatización y sistema"],
    "首页": ["Home", "ホーム", "Inicio"],
    "浏览器窗口": ["Browser Windows", "ブラウザウィンドウ", "Ventanas"],
    "分组管理": ["Groups", "グループ管理", "Grupos"],
    "代理 IP": ["Proxies", "プロキシ IP", "Proxies"],
    "密码保险箱": ["Password Vault", "パスワード保管庫", "Bóveda de contraseñas"],
    "Fernet 本地加密凭证库，支持一窗多站账号密码、实时 6 位 2FA 验证码与一键生物特征填入": [
      "Fernet-encrypted local credential vault with multi-site logins per window, live 2FA codes, and one-click autofill",
      "Fernet 暗号化ローカル保管庫：1ウィンドウ複数サイトのID/パスワード、リアルタイム 2FA、ワンクリック自動入力に対応",
      "Bóveda local cifrada con Fernet: múltiples cuentas por ventana, códigos 2FA en vivo y autocompletado",
    ],
    "从窗口同步": ["Sync from Windows", "ウィンドウから同期", "Sincronizar ventanas"],
    "新增凭证": ["New Credential", "認証情報を追加", "Nueva credencial"],
    "编辑凭证": ["Edit Credential", "認証情報を編集", "Editar credencial"],
    "站点 / 名称": ["Site / Name", "サイト / 名称", "Sitio / Nombre"],
    "账号": ["Account", "アカウント", "Cuenta"],
    "绑定窗口": ["Bound Window", "紐付けウィンドウ", "Ventana vinculada"],
    "2FA 验证码": ["2FA Code", "2FA コード", "Código 2FA"],
    "复制密码": ["Copy Password", "パスワードコピー", "Copiar clave"],
    "填入": ["Autofill", "自動入力", "Rellenar"],
    "编辑": ["Edit", "編集", "Editar"],
    "生成强密码": ["Generate", "強力生成", "Generar"],
    "密码保险箱暂无凭证": ["Vault is empty", "保管庫に認証情報がありません", "La bóveda está vacía"],
    "所有密码与 2FA 密钥均经 Fernet 加密保存在本机，支持一窗多站管理与一键填入": [
      "All passwords and 2FA secrets are Fernet-encrypted locally with multi-site support",
      "パスワードと 2FA 鍵はすべてローカルで Fernet 暗号化保存されます",
      "Todas las contraseñas y claves 2FA se cifran localmente con Fernet",
    ],
    "扩展中心": ["Extensions", "拡張機能", "Extensiones"],
    "定时任务": ["Schedules", "スケジュール", "Programación"],
    "操作日志": ["Activity Logs", "操作ログ", "Registros"],
    "设置": ["Settings", "設定", "Ajustes"],
    "使用帮助": ["Help", "ヘルプ", "Ayuda"],
    "导航": ["Menu", "メニュー", "Menú"],
    "主导航": ["Main Navigation", "メインナビゲーション", "Navegación principal"],
    "关闭导航": ["Close navigation", "ナビゲーションを閉じる", "Cerrar navegación"],
    "快速查找…": ["Quick find…", "クイック検索…", "Búsqueda rápida…"],
    "快速查找窗口 (⌘K)": ["Quick find window (⌘K)", "ウィンドウをクイック検索 (⌘K)", "Buscar ventana (⌘K)"],
    "引擎检测中…": ["Detecting engine…", "エンジン検出中…", "Detectando motor…"],
    "界面语言": ["Interface Language", "表示言語", "Idioma de interfaz"],
    "外观与语言": ["Appearance & Language", "外観と言語", "Apariencia e idioma"],
    "外观模式": ["Appearance", "外観モード", "Apariencia"],
    "切换控制面板的浅色与深色基础外观": [
      "Switch between light and dark panel surfaces",
      "コントロールパネルのライト / ダーク外観を切り替え",
      "Cambia entre modo claro y oscuro del panel",
    ],
    "浅色": ["Light", "ライト", "Claro"],
    "深色": ["Dark", "ダーク", "Oscuro"],
    "强调色": ["Accent Color", "アクセントカラー", "Color de acento"],
    "主按钮、选中态与高亮元素的配色风格": [
      "Color used for primary buttons, selections, and highlights",
      "主要ボタン・選択状態・ハイライトの配色",
      "Color para botones principales, selección y resaltado",
    ],
    "界面字体": ["Interface Font", "表示フォント", "Fuente de interfaz"],
    "切换控制台排版字体，不影响浏览器窗口字体指纹": [
      "Panel typography only; never affects browser window font fingerprints",
      "パネルの表示フォントのみ変更（ウィンドウのフォント指紋には影響しません）",
      "Solo tipografía del panel; no afecta las huellas de fuente",
    ],
    "无衬线": ["Sans", "サンセリフ", "Sans"],
    "系统原生": ["System", "システム", "Sistema"],
    "衬线体": ["Serif", "セリフ", "Serif"],
    "等宽体": ["Mono", "等幅", "Monoespaciada"],
    "字体大小": ["Font Size", "文字サイズ", "Tamaño de fuente"],
    "调整控制面板整体文字与控件缩放比例": [
      "Adjust overall text and control scale of the panel",
      "コントロールパネル全体の文字・UIサイズを調整",
      "Ajusta la escala general de texto y controles del panel",
    ],
    "小": ["Small", "小", "Pequeño"],
    "大": ["Large", "大", "Grande"],
    "用量统计": ["Usage & Limits", "使用量・統計", "Uso y límites"],
    "实时统计": ["Live", "リアルタイム", "En vivo"],
    "窗口活动": ["Window Activity", "ウィンドウ活動", "Actividad de ventanas"],
    "窗口启动次数": ["Window launches", "ウィンドウ起動数", "Inicios de ventana"],
    "模型与 Token 用量": ["Models & Tokens", "モデルとトークン", "Modelos y tokens"],
    "Token 消耗": ["Token usage", "トークン消費", "Consumo de tokens"],
    "跟踪一段时间内发送的模型调用与 Token 消耗趋势": ["Track model calls and token usage over time", "期間ごとのモデル呼び出しとトークン消費を追跡", "Sigue el consumo de modelos y tokens en el tiempo"],
    "7 天": ["7d", "7日間", "7 días"],
    "30 天": ["30d", "30日間", "30 días"],
    "按窗口": ["By profile", "プロファイル別", "Por perfil"],
    "按平台": ["By platform", "プラットフォーム別", "Por plataforma"],
    "按模型": ["By model", "モデル別", "Por modelo"],
    "输入/输出": ["In / Out", "入力/出力", "Entrada/Salida"],
    "并发与启动行为": ["Concurrency & launch", "同時実行・起動設定", "Concurrencia e inicio"],
    "代理与安全": ["Proxy & Security", "プロキシとセキュリティ", "Proxy y seguridad"],
    "出口检测与防探测": ["Exit IP check & anti-probe", "出口IP確認・スキャン防護", "Chequeo de IP y protección"],
    "出口检测地址": ["Exit IP Check URL", "出口IP検出URL", "URL de verificación IP"],
    "巡检间隔": ["Probe Interval", "ヘルスチェック間隔", "Intervalo de chequeo"],
    "分钟": ["min", "分", "min"],
    "推荐": ["Recommended", "推奨", "Recomendado"],
    "开启后浏览器在后台静默运行，不弹出桌面窗口": ["Run browsers silently in background without desktop windows", "デスクトップウィンドウを表示せずバックグラウンドで実行", "Ejecuta navegadores en segundo plano sin abrir ventanas"],
    "代理连通性检测失败时阻止开窗，避免直连暴露真实 IP": ["Block launch if proxy check fails to prevent direct IP leaks", "プロキシ検証失敗時に起動を停止し、実IP漏洩を防止", "Bloquea el inicio si falla el proxy para evitar fugas de IP"],
    "巡检间隔设为 0 可关闭后台自动巡检": ["Set probe interval to 0 to disable background checks", "0 に設定するとバックグラウンド巡回を無効化します", "Configura 0 para desactivar las comprobaciones en segundo plano"],
    "Fernet 加密": ["Fernet encrypted", "Fernet 暗号化", "Cifrado Fernet"],
    "审批模式": ["Approval", "承認モード", "Aprobación"],
    "自动模式": ["Semi-Auto", "自動モード", "Semiauto"],
    "Solo 模式": ["Solo", "Solo モード", "Modo Solo"],
    "账号登录与内容发布均需人工确认": ["Confirm before account logins and publishing", "ログインと投稿の両方で確認を要求", "Confirma inicios de sesión y publicaciones"],
    "常规操作自动执行，仅最终发布前确认": ["Auto-run actions; confirm only before publish", "通常操作は自動、最終投稿前のみ確認", "Ejecuta en automático; confirma antes de publicar"],
    "全程自主并发执行，适合批量矩阵任务": ["Fully autonomous parallel execution for matrix runs", "完全自律の並列実行、大規模運用向け", "Ejecución autónoma en paralelo para tareas en lote"],
    "重置 Token": ["Reset Tokens", "トークン初期化", "Reiniciar tokens"],
    "模型 Token 用量": ["Model Token Usage", "モデル Token 使用量", "Uso de tokens"],
    "窗口使用次数": ["Window Launches", "ウィンドウ起動数", "Aperturas de ventana"],
    "今日开窗配额": ["Daily Quota", "本日の起動枠", "Cuota diaria"],
    "模型明细": ["By Model", "モデル別", "Por modelo"],
    "窗口排行": ["Top Windows", "ウィンドウ別", "Ventanas más usadas"],
    "暂无模型调用记录": ["No model calls yet", "モデル呼び出し履歴なし", "Sin llamadas registradas"],
    "暂无窗口启动记录": ["No window launches yet", "ウィンドウ起動履歴なし", "Sin aperturas registradas"],
    "极简蓝": ["Blue", "ブルー", "Azul"],
    "翡翠绿": ["Emerald", "エメラルド", "Esmeralda"],
    "蓝色": ["Blue", "ブルー", "Azul"],
    "绿色": ["Green", "グリーン", "Verde"],
    "紫色": ["Purple", "パープル", "Morado"],
    "橙色": ["Orange", "オレンジ", "Naranja"],
    "红色": ["Red", "レッド", "Rojo"],
    "拉取模型": ["Fetch models", "モデル取得", "Obtener modelos"],
    "拉取中…": ["Fetching…", "取得中…", "Obteniendo…"],
    "语音输入指令": ["Voice input", "音声入力", "Entrada de voz"],
    "语音输入": ["Voice input", "音声入力", "Entrada de voz"],
    "停止录音": ["Stop recording", "録音を停止", "Detener grabación"],
    "正在同步浏览器实时画面…": ["Syncing live browser viewport…", "ブラウザ画面を同期中…", "Sincronizando vista del navegador…"],
    "正在建立本地低延迟投屏通道": ["Establishing low-latency local stream", "低遅延ローカルストリームを接続中", "Estableciendo transmisión local de baja latencia"],
    "编辑标签": ["Edit tags", "タグを編集", "Editar etiquetas"],
    "当前标签": ["Current tags", "現在のタグ", "Etiquetas actuales"],
    "新增标签": ["Add tag", "タグを追加", "Añadir etiqueta"],
    "已有标签（点击快速增删）": ["Existing tags (click to toggle)", "既存タグ（クリックで切替）", "Etiquetas existentes (clic para alternar)"],
    "暂未添加标签": ["No tags yet", "タグ未設定", "Sin etiquetas"],
    "收起": ["Hide", "閉じる", "Ocultar"],
    "暮光紫": ["Violet", "バイオレット", "Violeta"],
    "暖琥珀": ["Amber", "アンバー", "Ámbar"],
    "珊瑚红": ["Rose", "ローズ", "Rosa"],
    "仅影响控制面板显示，不影响浏览器窗口指纹": [
      "Panel UI only; never affects browser window fingerprints",
      "コントロールパネルの表示のみ変更（ブラウザ指紋には影響しません）",
      "Solo interfaz del panel; no afecta las huellas de las ventanas",
    ],
    "运行": ["Runtime", "実行設定", "Ejecución"],
    "数据": ["Data", "データ", "Datos"],
    "引擎": ["Engine", "エンジン", "Motor"],
    "最大同时运行": ["Max Concurrent", "最大同時起動数", "Máx. simultáneas"],
    "默认无头模式": ["Default Headless", "既定ヘッドレス", "Modo headless"],
    "启动时打开本地页面": ["Open Local Page on Launch", "起動時にローカルページを開く", "Abrir página local al iniciar"],
    "环境上限": ["Profile Limit", "環境上限", "Límite de perfiles"],
    "每日打开上限": ["Daily Launch Limit", "1日の起動上限", "Límite diario"],
    "检测地址": ["Check Endpoint", "チェック URL", "URL de verificación"],
    "巡检间隔（分钟）": ["Health Check Interval (min)", "巡回間隔（分）", "Intervalo de revisión (min)"],
    "启动前必须代理可用": ["Require Healthy Proxy", "起動前にプロキシ正常を必須化", "Requerir proxy activo"],
    "本地端口扫描防护": ["Port Scan Protection", "ローカルポートスキャン保護", "Protección contra escaneo de puertos"],
    "开启（推荐）": ["Enabled (Recommended)", "有効（推奨）", "Activado (Recomendado)"],
    "拦截外部网页通过 HTTP / WebSocket 探测本机 127.0.0.1 / localhost 端口": [
      "Block remote sites from probing local 127.0.0.1 / localhost ports via HTTP or WebSocket",
      "外部サイトによる 127.0.0.1 / localhost ポート探索（HTTP / WebSocket）を遮断",
      "Bloquea sitios externos que escanean puertos 127.0.0.1 / localhost vía HTTP o WebSocket",
    ],
    "放行本地端口（可选）": ["Allowed Local Ports (Optional)", "許可ローカルポート（任意）", "Puertos locales permitidos (opcional)"],
    "如 3000,8080": ["e.g. 3000,8080", "例: 3000,8080", "ej. 3000,8080"],
    "仅允许外部网页访问的本机端口，英文逗号分隔": [
      "Comma-separated local ports allowed for remote pages",
      "外部サイトからのアクセスを許可するポート（カンマ区切り）",
      "Puertos locales permitidos separados por comas",
    ],
    "环境配置": ["Profiles Config", "環境設定", "Configuración de perfiles"],
    "备份": ["Backup", "バックアップ", "Respaldo"],
    "数据目录": ["Data Directory", "データディレクトリ", "Directorio de datos"],

    // Page subtitles
    "工作区运行态势、内核指纹实测与最近审计轨迹": [
      "Workspace status, live kernel fingerprint probes, and recent audit activity",
      "ワークスペース稼働状況、カーネル指紋実測、最近の操作履歴",
      "Estado del espacio, pruebas de huella del núcleo y actividad reciente",
    ],
    "管理独立浏览器环境、代理与登录状态": [
      "Manage isolated browser profiles, proxies, and login sessions",
      "独立ブラウザ環境、プロキシ、ログイン状態を管理",
      "Gestiona entornos aislados, proxies y sesiones iniciadas",
    ],
    "按业务线、平台赛道或团队矩阵归类浏览器环境，支持一键筛选与批量迁移": [
      "Organize profiles by business line or team with one-click filtering and bulk moves",
      "事業別・チーム別に環境を分類し、ワンクリック絞り込みや一括移動に対応",
      "Organiza perfiles por línea o equipo con filtros rápidos y migración masiva",
    ],
    "管理住宅与机房代理池，支持直接粘贴代理商 curl 命令自动识别与出口归属地检测": [
      "Manage residential and datacenter proxies with curl auto-parse and exit geo lookup",
      "住宅・DCプロキシを一元管理。curl コマンド貼り付け自動解析と出口地域検出に対応",
      "Gestiona proxies residenciales y datacenter con detección automática de curl y geolocalización",
    ],
    "上传 Chromium 扩展包（.crx / MV2·MV3 .zip），按窗口独立分配挂载并隔离本地存储数据": [
      "Upload Chromium extensions (.crx / MV2·MV3 .zip) and assign per window with isolated storage",
      "Chromium 拡張（.crx / .zip）をアップロードし、ウィンドウ別に独立割り当て",
      "Sube extensiones Chromium (.crx / .zip) y asígnalas por ventana con almacenamiento aislado",
    ],
    "跨时区无人值守调度：支持定时批量开窗、夜间休眠回收与静默 Cookie Robot 自动养号": [
      "Unattended scheduling: timed batch launches, idle sleep, and silent Cookie Robot warm-up",
      "時差対応の無人スケジュール：一括起動、夜間休止、サイレント Cookie Robot 自動育成",
      "Programación desatendida: aperturas por lotes, suspensión y Cookie Robot automático",
    ],
    "本机所有环境、代理与会话操作记录": [
      "Local audit trail of all profile, proxy, and session actions",
      "すべての環境・プロキシ・セッションの操作履歴",
      "Historial local de perfiles, proxies y sesiones",
    ],
    "运行参数、代理检测与数据管理": [
      "Runtime parameters, proxy checks, and local data backup",
      "動作設定、プロキシ検出、データ管理",
      "Parámetros de ejecución, pruebas de proxy y respaldo de datos",
    ],
    "代理配置、指纹隔离、多窗口运营与外部 AI 接入指南": [
      "Guides for proxy setup, fingerprint isolation, multi-window ops, and AI integration",
      "プロキシ設定、指紋分離、マルチウィンドウ運用、外部 AI 連携ガイド",
      "Guías de proxies, aislamiento de huella, operación multiventana e integración IA",
    ],

    // Home & KPIs
    "无法连接本地服务，请确认 Moltskin 正在运行。": [
      "Cannot reach local service. Please ensure Moltskin is running.",
      "ローカルサービスに接続できません。Moltskin が起動中か確認してください。",
      "No se puede conectar al servicio local. Asegúrate de que Moltskin esté activo.",
    ],
    "重试": ["Retry", "再試行", "Reintentar"],
    "查看日志": ["View Logs", "ログを見る", "Ver registros"],
    "AI 中控": ["AI Agent", "AI 中枢", "Agente IA"],
    "打开 AI 中控 (⌘J)": ["Open AI Agent (⌘J)", "AI 中枢を開く (⌘J)", "Abrir Agente IA (⌘J)"],
    "打开 AI 中控": ["Open AI Agent", "AI 中枢を開く", "Abrir Agente IA"],
    "创建窗口": ["New Window", "新規ウィンドウ", "Nueva ventana"],
    "内核指纹实测": ["Kernel Fingerprint Probe", "カーネル指紋実測", "Prueba de huella del núcleo"],
    "正在读取环境…": ["Loading environments…", "環境を読み込み中…", "Cargando entornos…"],
    "查看实测": ["View Probe", "実測を見る", "Ver prueba"],
    "创建浏览器环境": ["Create Browser Profile", "ブラウザ環境を作成", "Crear entorno"],
    "运行中环境": ["Running Profiles", "起動中の環境", "Entornos activos"],
    "全部窗口": ["All Windows", "すべて表示", "Todas las ventanas"],
    "最近动态": ["Recent Activity", "最近のアクティビティ", "Actividad reciente"],
    "最近操作": ["Recent Actions", "最近の操作", "Acciones recientes"],
    "环境总数": ["Total Profiles", "環境総数", "Total de entornos"],
    "运行中": ["Running", "起動中", "En ejecución"],
    "可用代理": ["Healthy Proxies", "有効プロキシ", "Proxies activos"],
    "今日启动": ["Launches Today", "本日の起動", "Aperturas hoy"],

    // Browser Windows toolbar & table
    "全部": ["All", "すべて", "Todos"],
    "已打开": ["Running", "起動中", "Abiertas"],
    "未打开": ["Never Opened", "未起動", "Sin abrir"],
    "未运行": ["Stopped", "停止中", "Detenidas"],
    "异常": ["Error", "エラー", "Con error"],
    "打开": ["Launch", "開く", "Abrir"],
    "关闭": ["Close", "閉じる", "Cerrar"],
    "取消": ["Cancel", "キャンセル", "Cancelar"],
    "确定": ["Confirm", "確定", "Confirmar"],
    "保存": ["Save", "保存", "Guardar"],
    "完成": ["Done", "完了", "Listo"],
    "刷新": ["Refresh", "更新", "Actualizar"],
    "刷新列表": ["Refresh List", "リスト更新", "Actualizar lista"],
    "添加": ["Add", "追加", "Añadir"],
    "新建": ["New", "新規", "Nuevo"],
    "复制": ["Copy", "コピー", "Copiar"],
    "粘贴": ["Paste", "貼り付け", "Pegar"],
    "清空": ["Clear", "クリア", "Limpiar"],
    "测试": ["Test", "テスト", "Probar"],
    "导入": ["Import", "インポート", "Importar"],
    "导出": ["Export", "エクスポート", "Exportar"],
    "导入配置": ["Import Profiles", "設定をインポート", "Importar configuración"],
    "导入 JSON": ["Import JSON", "JSON インポート", "Importar JSON"],
    "导出 JSON": ["Export JSON", "JSON エクスポート", "Exportar JSON"],
    "导出 cookies.txt": ["Export cookies.txt", "cookies.txt を出力", "Exportar cookies.txt"],
    "导出备份": ["Export Backup", "バックアップ出力", "Exportar copia"],
    "恢复备份": ["Restore Backup", "バックアップ復元", "Restaurar copia"],
    "清理缓存（保登录态）": ["Clear Cache (Keep Logins)", "キャッシュ削除（ログイン保持）", "Limpiar caché (mantener sesiones)"],
    "关联风险": ["IP Conflict", "IP 重複警告", "Riesgo de IP"],
    "批量导入": ["Bulk Import", "一括インポート", "Importación masiva"],
    "筛选": ["Filter", "絞り込み", "Filtrar"],
    "清除筛选": ["Clear Filters", "絞り込み解除", "Limpiar filtros"],
    "取消选择": ["Deselect", "選択解除", "Deseleccionar"],
    "移入回收站": ["Move to Trash", "ゴミ箱へ移動", "Mover a papelera"],
    "永久删除": ["Delete Permanently", "完全削除", "Eliminar permanentemente"],
    "移动分组": ["Move Group", "グループ移動", "Mover de grupo"],
    "编辑标签": ["Edit Tags", "タグ編集", "Editar etiquetas"],
    "编辑指纹设置": ["Edit Fingerprint", "指紋設定を編集", "Editar huella"],
    "窗口排列": ["Arrange Windows", "ウィンドウ整列", "Organizar ventanas"],
    "宫格平铺运行窗口": ["Tile Running Windows", "起動中ウィンドウを並べる", "Organizar en cuadrícula"],
    "同步器": ["Synchronizer", "同期操作", "Sincronizador"],
    "开启实时同步": ["Start Live Sync", "リアルタイム同期開始", "Iniciar sincronización"],
    "同步打开网址": ["Sync Open URL", "URL を一斉に開く", "Abrir URL sincronizada"],
    "自动养号": ["Cookie Robot", "自動育成", "Cookie Robot"],
    "开始养号预热": ["Start Warm-up", "育成を開始", "Iniciar calentamiento"],
    "书签预设": ["Bookmarks", "ブックマーク", "Marcadores"],
    "套用模板": ["Apply Template", "テンプレート適用", "Aplicar plantilla"],
    "更多创建方式": ["More Create Options", "その他の作成方法", "Más opciones"],
    "表格视图": ["Table View", "テーブル表示", "Vista de tabla"],
    "卡片视图": ["Card View", "カード表示", "Vista de tarjetas"],
    "显示列": ["Columns", "表示列", "Columnas"],
    "视图": ["View", "表示", "Vista"],
    "回收站": ["Trash", "ゴミ箱", "Papelera"],
    "查看全部环境": ["View All Profiles", "すべての環境を表示", "Ver todos los entornos"],
    "前往浏览器窗口": ["Go to Windows", "ウィンドウへ移動", "Ir a ventanas"],
    "前往代理 IP": ["Go to Proxies", "プロキシへ移動", "Ir a proxies"],
    "窗口名称": ["Window Name", "ウィンドウ名", "Nombre de ventana"],
    "名称": ["Name", "名前", "Nombre"],
    "序号": ["#", "番号", "N.º"],
    "分组": ["Group", "グループ", "Grupo"],
    "标签": ["Tags", "タグ", "Etiquetas"],
    "备注": ["Notes", "メモ", "Notas"],
    "代理": ["Proxy", "プロキシ", "Proxy"],
    "环境": ["Profile", "環境", "Entorno"],
    "状态": ["Status", "状態", "Estado"],
    "操作": ["Actions", "操作", "Acciones"],
    "时间": ["Time", "日時", "Hora"],
    "动作": ["Action", "操作", "Acción"],
    "对象": ["Target", "対象", "Objetivo"],
    "详情": ["Details", "詳細", "Detalles"],
    "网址": ["URL", "URL", "URL"],
    "端口": ["Port", "ポート", "Puerto"],
    "创建时间": ["Created", "作成日時", "Creado"],
    "窗口数": ["Windows", "ウィンドウ数", "Ventanas"],
    "绑定环境": ["Bound Profiles", "紐付け環境", "Entornos vinculados"],
    "成员预览": ["Members", "メンバー", "Miembros"],
    "书签名称": ["Bookmark Name", "ブックマーク名", "Nombre del marcador"],
    "文件夹 / 范围": ["Folder / Scope", "フォルダ / 範囲", "Carpeta / Alcance"],
    "名称 / 地址": ["Name / Host", "名称 / アドレス", "Nombre / Dirección"],
    "出口 IP / 地区": ["Exit IP / Region", "出口 IP / 地域", "IP de salida / Región"],
    "状态 / 延迟": ["Status / Latency", "状態 / 遅延", "Estado / Latencia"],
    "最近检测": ["Last Checked", "最終チェック", "Última prueba"],
    "任务名称 / 作用范围": ["Task / Scope", "タスク名 / 対象", "Tarea / Alcance"],
    "动作类型": ["Action Type", "アクション種別", "Tipo de acción"],
    "触发周期": ["Schedule", "実行周期", "Frecuencia"],
    "下次触发 / 最近结果": ["Next Run / Last Result", "次回実行 / 直近結果", "Próxima / Último resultado"],
    "启用与操作": ["Enabled & Actions", "有効 / 操作", "Estado y acciones"],
    "加载中…": ["Loading…", "読み込み中…", "Cargando…"],
    "是": ["Yes", "はい", "Sí"],
    "否": ["No", "いいえ", "No"],
    "可选": ["Optional", "任意", "Opcional"],
    "未分组": ["Ungrouped", "未分類", "Sin grupo"],
    "选择": ["Select", "選択", "Seleccionar"],
    "选择文件": ["Choose File", "ファイルを選択", "Elegir archivo"],
    "后退": ["Back", "戻る", "Atrás"],
    "前进": ["Forward", "進む", "Adelante"],
    "显示更多": ["Show More", "もっと見る", "Mostrar más"],
    "搜索窗口名称、标签或备注…": [
      "Search window name, tags, or notes…",
      "ウィンドウ名・タグ・メモを検索…",
      "Buscar nombre, etiquetas o notas…",
    ],

    // Groups, Proxies, Extensions, Schedules, Logs
    "新建分组": ["New Group", "新規グループ", "Nuevo grupo"],
    "分组列表": ["Group List", "グループ一覧", "Lista de grupos"],
    "分组名称": ["Group Name", "グループ名", "Nombre del grupo"],
    "代理列表": ["Proxy List", "プロキシ一覧", "Lista de proxies"],
    "添加 / 粘贴代理": ["Add / Paste Proxy", "プロキシ追加 / 貼付", "Añadir / Pegar proxy"],
    "粘贴 / 添加代理": ["Paste / Add Proxy", "プロキシ貼付 / 追加", "Pegar / Añadir proxy"],
    "批量导入代理": ["Bulk Import Proxies", "プロキシ一括インポート", "Importar proxies"],
    "全部检测": ["Check All", "すべて検証", "Probar todos"],
    "检测代理": ["Check Proxy", "プロキシ検証", "Probar proxy"],
    "检测代理连通": ["Test Connectivity", "接続テスト", "Probar conexión"],
    "先测连通": ["Test First", "先に接続テスト", "Probar antes"],
    "保存并检测": ["Save & Check", "保存して検証", "Guardar y probar"],
    "检测本机 IP": ["Check Local IP", "ローカル IP 確認", "Ver IP local"],
    "刷新本机 IP": ["Refresh Local IP", "ローカル IP 更新", "Actualizar IP local"],
    "识别填入": ["Parse & Fill", "自動解析して入力", "Analizar y rellenar"],
    "解析填入": ["Parse & Fill", "解析して入力", "Analizar y rellenar"],
    "可用": ["Healthy", "正常", "Activo"],
    "不可用": ["Unavailable", "利用不可", "No disponible"],
    "未检测": ["Unchecked", "未検証", "Sin probar"],
    "代理池还没有记录": ["No proxies yet", "プロキシがまだありません", "Aún no hay proxies"],
    "没有匹配的代理": ["No matching proxies", "一致するプロキシがありません", "Sin proxies coincidentes"],
    "代理方式": ["Protocol", "プロトコル", "Protocolo"],
    "代理账号": ["Username", "ユーザー名", "Usuario"],
    "代理密码": ["Password", "パスワード", "Contraseña"],
    "不使用代理": ["No Proxy (Direct)", "プロキシ未使用（直接）", "Sin proxy (directo)"],
    "直": ["Direct", "直", "Directo"],
    "IP查询渠道": ["IP Lookup Provider", "IP 照会プロバイダ", "Proveedor de IP"],
    "IPinfo（推荐）": ["IPinfo (Recommended)", "IPinfo（推奨）", "IPinfo (Recomendado)"],
    "ipify + 本地库": ["ipify + Local DB", "ipify + ローカルDB", "ipify + Base local"],
    "上传扩展": ["Upload Extension", "拡張をアップロード", "Subir extensión"],
    "保存分配": ["Save Assignment", "割り当てを保存", "Guardar asignación"],
    "新建任务": ["New Task", "新規タスク", "Nueva tarea"],
    "创建自定义任务": ["Create Custom Task", "カスタムタスク作成", "Crear tarea personalizada"],
    "调度计划列表": ["Scheduled Tasks", "スケジュール一覧", "Tareas programadas"],
    "快捷模板": ["Quick Presets", "クイックテンプレート", "Plantillas rápidas"],
    "早间开窗": ["Morning Launch", "朝の起動", "Apertura matutina"],
    "静默养号": ["Silent Warm-up", "自動育成", "Calentamiento"],
    "夜间休眠": ["Night Sleep", "夜間休止", "Suspensión nocturna"],
    "还没有安装扩展": ["No extensions installed", "拡張機能は未インストールです", "Sin extensiones instaladas"],
    "上传 .crx 或 .zip 扩展包后，可按分组或单窗口独立挂载，数据物理隔离": [
      "Upload a .crx or .zip package to assign per group or window with isolated storage",
      ".crx / .zip をアップロードするとグループ・ウィンドウ別に独立マウントできます",
      "Sube un paquete .crx o .zip para asignarlo por grupo o ventana con almacenamiento aislado",
    ],
    "AI 中控执行": ["AI Agent Action", "AI 中枢実行", "Acción del Agente IA"],
    "排列运行窗口": ["Arrange Windows", "ウィンドウ整列", "Organizar ventanas"],
    "随机生成指纹": ["Randomize Fingerprint", "指紋ランダム生成", "Huella aleatoria"],
    "全部日志": ["All Logs", "すべてのログ", "Todos los registros"],

    // Profile Editor & Fingerprint Settings
    "基本信息": ["Basic Info", "基本情報", "Información básica"],
    "代理设置": ["Proxy", "プロキシ設定", "Proxy"],
    "指纹设置": ["Fingerprint", "指紋設定", "Huella digital"],
    "启动设置": ["Startup", "起動設定", "Inicio"],
    "硬件资源": ["Hardware", "ハードウェア", "Hardware"],
    "社媒与账号": ["Accounts", "SNS・アカウント", "Cuentas"],
    "一键生成 / 换一套": ["Randomize Profile", "ワンクリック生成 / 変更", "Generar / Cambiar"],
    "一键随机生成指纹配置": ["Randomize Fingerprint Preset", "指紋プリセットをランダム生成", "Generar huella aleatoria"],
    "按代理对齐": ["Align to Proxy", "プロキシに合わせる", "Alinear al proxy"],
    "恢复默认": ["Reset Defaults", "デフォルトに戻す", "Restablecer"],
    "浏览器内核": ["Browser Engine", "ブラウザエンジン", "Motor de navegador"],
    "启动内核版本": ["Engine Version", "エンジンバージョン", "Versión del motor"],
    "跟随本机默认": ["Follow Host Default", "本機デフォルトに従う", "Predeterminado local"],
    "跟随系统": ["Follow System", "システムに従う", "Seguir al sistema"],
    "由 Chromium 分配": ["Auto (Chromium)", "Chromium 自動割当", "Automático (Chromium)"],
    "浏览器默认": ["Browser Default", "ブラウザ標準", "Predeterminado"],
    "Chromium 默认": ["Chromium Default", "Chromium 標準", "Predeterminado Chromium"],
    "标准": ["Standard", "標準", "Estándar"],
    "限制读取": ["Limited", "制限あり", "Limitado"],
    "限制读数上限": ["Cap Reported Value", "報告上限を制限", "Limitar valor reportado"],
    "由网站请求授权": ["Ask per Site", "サイト毎に確認", "Preguntar por sitio"],
    "始终阻止": ["Always Block", "常にブロック", "Bloquear siempre"],
    "网站首选语言": ["Website Language", "サイト優先言語", "Idioma del sitio"],
    "时区": ["Timezone", "タイムゾーン", "Zona horaria"],
    "启动窗口大小": ["Window Size", "起動ウィンドウサイズ", "Tamaño de ventana"],
    "屏幕分辨率与像素比": ["Screen & DPR", "画面解像度と倍率", "Pantalla y DPR"],
    "运行平台与架构": ["Platform & Arch", "プラットフォーム・構成", "Plataforma y arquitectura"],
    "WebGL 显卡型号": ["WebGL GPU", "WebGL GPU モデル", "GPU WebGL"],
    "本机字体访问": ["Local Fonts", "ローカルフォント", "Fuentes locales"],
    "标准（由站点请求授权）": ["Standard (Ask per site)", "標準（サイト毎に許可）", "Estándar (preguntar)"],
    "受限（禁止枚举）": ["Restricted (No enumeration)", "制限（列挙を禁止）", "Restringido (sin listar)"],
    "Canvas 像素读取": ["Canvas Readback", "Canvas 読み取り", "Lectura de Canvas"],
    "WebGL 显卡信息": ["WebGL Debug Info", "WebGL GPU 情報", "Info WebGL"],
    "Canvas 与 WebGL 像素噪声": ["Canvas & WebGL Noise", "Canvas / WebGL ノイズ", "Ruido Canvas y WebGL"],
    "AudioContext 指纹噪声": ["AudioContext Noise", "AudioContext ノイズ", "Ruido AudioContext"],
    "摄像头和麦克风": ["Camera & Microphone", "カメラ・マイク", "Cámara y micrófono"],
    "地理位置": ["Geolocation", "位置情報", "Geolocalización"],
    "跟随代理 IP 自动拟真": ["Auto-match Proxy IP", "プロキシ IP に自動追従", "Automático según proxy"],
    "自定义经纬度坐标": ["Custom Coordinates", "カスタム緯度経度", "Coordenadas personalizadas"],
    "WebRTC 公网 IP 保护": ["WebRTC Protection", "WebRTC IP 保護", "Protección WebRTC"],
    "标准（绑定代理时自动禁用非代理 UDP）": [
      "Standard (Disable non-proxied UDP when proxied)",
      "標準（プロキシ利用時に非経由 UDP を自動無効化）",
      "Estándar (desactiva UDP directo con proxy)",
    ],
    "按代理出口保护 WebRTC": ["Proxy Exit IP Rewrite", "プロキシ出口 IP で保護", "Proteger según IP de proxy"],
    "始终禁用非代理 UDP": ["Always Disable Direct UDP", "非経由 UDP を常に無効化", "Desactivar siempre UDP directo"],
    "逻辑处理器数量": ["CPU Cores", "論理プロセッサ数", "Núcleos CPU"],
    "设备内存容量": ["Device Memory", "デバイスメモリ", "Memoria del dispositivo"],
    "网页可读取的硬件信息": ["Hardware Reporting", "ハードウェア情報公開", "Reporte de hardware"],
    "渲染进程上限": ["Renderer Process Limit", "レンダラー上限", "Límite de procesos"],
    "JS 老生代堆上限": ["JS Heap Limit", "JS ヒープ上限", "Límite de heap JS"],
    "启动方式": ["Launch Mode", "起動モード", "Modo de inicio"],
    "启动页面": ["Startup Page", "起動ページ", "Página de inicio"],
    "沿用默认设置": ["Use Default Setting", "デフォルト設定を使用", "Usar predeterminado"],
    "恢复上次打开的标签页": ["Restore Last Session", "前回のタブを復元", "Restaurar pestañas anteriores"],
    "自定义网址（支持多标签页）": ["Custom URLs (Multi-tab)", "カスタム URL（複数タブ対応）", "URLs personalizadas"],
    "管理首页（全部环境）": ["Dashboard Home", "管理ホーム", "Panel principal"],
    "空白页": ["Blank Page", "空白ページ", "Página en blanco"],
    "静音播放": ["Mute Audio", "ミュート起動", "Silenciar audio"],
    "本地兼容性预览": ["Local Compatibility Preview", "ローカル互換プレビュー", "Vista previa local"],
    "Android 手机（移动触控模拟）": ["Android Phone (Mobile Touch)", "Android スマホ（モバイル）", "Teléfono Android (Móvil)"],
    "iPhone iOS（移动触控模拟）": ["iPhone iOS (Mobile Touch)", "iPhone iOS（モバイル）", "iPhone iOS (Móvil)"],
    "留空使用所选内核的默认 User-Agent": [
      "Leave empty to use default User-Agent",
      "空欄でカーネル既定の User-Agent を使用",
      "Vacío para usar el User-Agent predeterminado",
    ],
    "设为启动页": ["Set as Startup", "起動ページに設定", "Fijar al inicio"],
    "运行自检": ["Run Self-Check", "セルフチェック実行", "Ejecutar verificación"],
    "指纹自检": ["Fingerprint Check", "指紋チェック", "Prueba de huella"],
    "预览验证码": ["Preview 2FA", "2FA コード確認", "Ver código 2FA"],
    "开始创建": ["Create Now", "作成を開始", "Crear ahora"],
    "从其他环境同步": ["Sync from Profile", "他環境から同期", "Sincronizar desde perfil"],
    "从其他环境复制": ["Copy from Profile", "他環境からコピー", "Copiar desde perfil"],

    // Settings & Side Agent
    "保存设置": ["Save Settings", "設定を保存", "Guardar ajustes"],
    "保存 AI 配置": ["Save AI Config", "AI 設定を保存", "Guardar config. IA"],
    "测试接口连通": ["Test API Connection", "API 接続テスト", "Probar conexión API"],
    "历史对话": ["Chat History", "チャット履歴", "Historial"],
    "新建对话": ["New Chat", "新しいチャット", "Nuevo chat"],
    "审批模式": ["Approval Mode", "承認モード", "Modo aprobación"],
    "自动模式": ["Auto Mode", "自動モード", "Modo automático"],
    "Solo模式": ["Solo Mode", "Solo モード", "Modo Solo"],
    "中控": ["Control", "中枢", "Control"],
    "同屏": ["Live Wall", "マルチ画面", "Muro en vivo"],
    "宽屏": ["Wide", "ワイド", "Ancho"],
    "引用窗口": ["Mention Window", "ウィンドウ指定", "Mencionar ventana"],
    "接管操控": ["Take Control", "操作を引き継ぐ", "Tomar control"],
    "后台继续": ["Continue in Background", "バックグラウンドで続行", "Seguir en segundo plano"],
    "收起桌面窗": ["Hide Desktop Window", "デスクトップ窓を隠す", "Ocultar ventana"],
    "显示桌面窗": ["Show Desktop Window", "デスクトップ窓を表示", "Mostrar ventana"],
    "关闭面板": ["Close Panel", "パネルを閉じる", "Cerrar panel"],
    "重新连接": ["Reconnect", "再接続", "Reconectar"],
    "浏览器": ["Browser", "ブラウザ", "Navegador"],
    "清空自定义输入": ["Clear Input", "入力をクリア", "Limpiar entrada"],
    "全窗口仿真输入相同文案": ["Type Same Text to All", "全ウィンドウに同じ文章を入力", "Mismo texto en todas"],
    "逐窗口分发不同文案": ["Type Per-Window Text", "ウィンドウ別に異なる文章を配布", "Texto distinto por ventana"],
    "开始仿真输入": ["Start Typing", "入力を開始", "Iniciar escritura"],

    // v0.11 Workspaces, Email Windows, AI Web Hub, E-Commerce & Scraper
    "基础环境": ["Profiles", "基本環境", "Perfiles"],
    "社媒运营": ["Social Ops", "SNS運用", "Redes sociales"],
    "AI 网页工作台": ["AI Web Studio", "AI Web スタジオ", "Estudio IA Web"],
    "AI 防封稳定窗口": ["AI Anti-Ban Windows", "AI 安定ウィンドウ", "Ventanas IA Estables"],
    "预设同宿主真机硬件画像、WebRTC 仅走代理与固定出口 IP 防跳锁": [
      "Same-host native GPU persona, strict WebRTC proxy routing, and fixed exit-IP drift lock",
      "ホスト同一GPU指紋、WebRTCプロキシ固定、出口IPドリフトロックを標準装備",
      "Huella GPU nativa del host, WebRTC forzado por proxy y bloqueo de cambio de IP",
    ],
    "一键新建": ["Quick Create", "ワンクリック作成", "Creación rápida"],
    "自定义新建": ["Custom Window", "カスタム作成", "Personalizar"],
    "全部平台": ["All Platforms", "すべてのプラットフォーム", "Todas las plataformas"],
    "全部状态": ["All Status", "すべての状態", "Todos los estados"],
    "已绑代理稳态": ["Proxied & Hardened", "プロキシ紐付済", "Con proxy estable"],
    "待绑代理": ["Needs Proxy", "プロキシ未設定", "Sin proxy"],
    "需加固": ["Needs Hardening", "強化が必要", "Requiere ajuste"],
    "窗口 / 硬件环境": ["Window / Hardware Persona", "ウィンドウ / ハードウェア", "Ventana / Hardware"],
    "指纹模式": ["Fingerprint Mode", "指紋モード", "Modo de huella"],
    "代理与固定 IP": ["Proxy & Exit-IP Lock", "プロキシと固定IP", "Proxy e IP fija"],
    "纯净真机 · 防降智": ["Pure Native · Anti-PoW", "純正ネイティブ・劣化防止", "Nativo puro · Anti-PoW"],
    "微噪隔离 · 防关联": ["Subtle Noise · Multi-Acct", "微細ノイズ・複数垢分離", "Ruido sutil · Multi-cuenta"],
    "绑定独立代理": ["Bind Dedicated Proxy", "専用プロキシを紐付", "Vincular proxy dedicado"],
    "未绑代理禁开": ["Proxy Required", "プロキシ必須ロック", "Proxy obligatorio"],
    "已锁 IP": ["IP Locked", "IPロック中", "IP bloqueada"],
    "锁定 IP": ["Lock IP", "IPをロック", "Bloquear IP"],
    "检测": ["Check", "検証", "Verificar"],
    "检测通过": ["Passed", "検証OK", "Verificado"],
    "有建议": ["Advisory", "推奨あり", "Con aviso"],
    "检测拦截": ["Blocked", "ブロック", "Bloqueado"],
    "资源与底座": ["Resources & Core", "リソース・基盤", "Recursos y base"],
    "代理 IP 池": ["Proxy Pool", "プロキシプール", "Pool de proxies"],
    "独享代理池": ["Dedicated Proxies", "専用プロキシプール", "Proxies dedicados"],
    "时间片与内存池": ["Memory Pool", "メモリプール", "Pool de memoria"],
    "管理指纹窗口": ["All Browser Windows", "すべてのウィンドウ", "Todas las ventanas"],
    "企业邮箱": ["Work Mail", "法人メール", "Correo corporativo"],
    "创建独立邮箱窗口": ["Create Dedicated Email Window", "専用メールウィンドウ作成", "Crear ventana de correo"],
    "社媒 / 业务平台（支持多选）": [
      "Social, Store, AI & Email Platforms (Multi-select)",
      "SNS・EC・AI・メールプラットフォーム（複数選択可）",
      "Plataformas sociales, tiendas, IA y correo (selección múltiple)",
    ],
    "社媒平台与账号托管（账密 / 2FA）": [
      "Platform Accounts & Auto-Login (Credentials / 2FA)",
      "プラットフォーム認証情報・2FA 管理",
      "Cuentas de plataforma y autocompletado (2FA)",
    ],
    "可选托管账密与 2FA": ["Optional credentials & 2FA", "認証情報・2FA（任意）", "Credenciales y 2FA opcionales"],
    "登录账号 / 邮箱 / 手机": ["Username / Email / Phone", "ログインID / メール / 電話", "Usuario / Correo / Teléfono"],
    "登录密码（Fernet 本地加密保存）": [
      "Password (Local Fernet Encrypted)",
      "パスワード（ローカル Fernet 暗号化）",
      "Contraseña (cifrada localmente con Fernet)",
    ],
    "留空不修改已存密码": ["Leave blank to keep existing password", "空欄で既存のパスワードを維持", "Dejar vacío para mantener"],
    "已加密保存密码（留空保持不变）": [
      "Encrypted password saved (leave blank to keep)",
      "暗号化保存済み（空欄で維持）",
      "Contraseña cifrada guardada (dejar vacío para mantener)",
    ],
    "打开窗口后支持一键拟人节律自动填入，避免粘贴风控。": [
      "Supports 1-click biometric keystroke autofill with zero DOM paste events.",
      "起動後にペースト検知を回避する人間らしいタイピング自動入力に対応。",
      "Autocompletado biométrico en 1 clic sin eventos de pegado.",
    ],
    "2FA 密钥（Base32 或 otpauth:// 链接）": [
      "2FA Secret (Base32 or otpauth:// URI)",
      "2FA シークレット（Base32 または otpauth://）",
      "Clave 2FA (Base32 o enlace otpauth://)",
    ],
    "已绑定 2FA 密钥（留空保持不变）": [
      "2FA secret bound (leave blank to keep)",
      "2FA 鍵設定済み（空欄で維持）",
      "Clave 2FA vinculada (dejar vacío para mantener)",
    ],
    "解绑 2FA": ["Unbind 2FA", "2FA 解除", "Desvincular 2FA"],
    "支持在窗口列表、窗口起始页实时生成 6 位动态码并一键填入。": [
      "Generates live 6-digit TOTP codes in the window list and start page.",
      "一覧とスタートページで6桁の動的コードをリアルタイム生成。",
      "Genera códigos TOTP de 6 dígitos en tiempo real.",
    ],
    "窗口排列": ["Tile Windows", "ウィンドウ整列", "Mosaico"],
    "同步器": ["Synchronizer", "シンクロナイザー", "Sincronizador"],
    "书签预设": ["Bookmarks", "ブックマーク", "Marcadores"],
    "创建窗口": ["Create Window", "ウィンドウ作成", "Crear ventana"],
    "编辑环境": ["Edit Window", "環境を編集", "Editar ventana"],
    "保存更改": ["Save Changes", "変更を保存", "Guardar cambios"],
    "多窗口同步器与群控分发（Synchronizer）": [
      "Multi-Window Synchronizer & Broadcast",
      "マルチウィンドウ同期・一括配信",
      "Sincronizador multi-ventana y difusión",
    ],
    "实时主从同步：未开启": ["Live Master-Follower Sync: Off", "リアルタイム同期：オフ", "Sincronización en vivo: Inactiva"],
    "开启实时同步": ["Start Live Sync", "同期を開始", "Iniciar sincronización"],
    "宫格平铺运行窗口": ["Tile Running Windows", "実行中ウィンドウを整列", "Organizar en cuadrícula"],
    "关闭面板": ["Close", "閉じる", "Cerrar"],
    "内存池": ["Memory Pool", "メモリ", "Memoria"],
    "内核": ["Kernel", "カーネル", "Motor"],
    "宿主": ["Host", "ホスト", "Host"],
    "收起": ["Collapse", "折りたたむ", "Ocultar"],
    "账号数据看板": ["Account Overview", "アカウント概要", "Resumen de cuentas"],
    "定时发帖日历": ["Post Calendar", "予約投稿カレンダー", "Calendario de publicaciones"],
    "定时发帖": ["Schedule Post", "予約投稿", "Programar"],
    "同步粉丝数": ["Sync Followers", "フォロワー同期", "Sincronizar seguidores"],
    "自动养号": ["Cookie Warm-up", "自動ウォームアップ", "Calentamiento"],
    "竞品与询盘监听": ["Competitor & Lead Radar", "競合・リード監視", "Radar de leads"],
    "我的跨境店铺": ["Store Isolation", "EC店舗分離", "Tiendas aisladas"],
    "网页数据采集": ["Web Scraper", "Webスクレイピング", "Extractor web"],
    "采集结果与导出": ["Scraped Leads & Export", "抽出結果・エクスポート", "Resultados y exportación"],
    "调度与系统": ["Automation & System", "自動化・システム", "Automatización y sistema"],
    "环境配额": ["Profile Quota", "プロファイル枠", "Cuota de perfiles"],
    "并发实例": ["Running Instances", "同時実行数", "Instancias activas"],
    "独立进程": ["Isolated", "独立プロセス", "Aisladas"],
    "代理通道": ["Proxy Routes", "プロキシ経路", "Rutas proxy"],
    "搜索名称、备注或 IP…": ["Search name, notes, or IP…", "名前・メモ・IPを検索…", "Buscar nombre, notas o IP…"],
    "全部字段": ["All Fields", "全項目", "Todos"],
    "包含": ["Contains", "含む", "Contiene"],
    "前往": ["Page", "移動", "Ir a"],
    "页": ["", "頁", ""],
    "10 条/页": ["10 / page", "10 件/頁", "10 / pág."],
    "交代一声，或输入 @ 点选哪一扇窗…": [
      "Describe a task, or type @ to target windows…",
      "タスクを入力、または @ で対象ウィンドウを選択…",
      "Escribe una tarea o usa @ para elegir ventanas…",
    ],
    "交代一声，或输入 @ 点选哪一扇窗...": [
      "Describe a task, or type @ to target windows...",
      "タスクを入力、または @ で対象ウィンドウを選択...",
      "Escribe una tarea o usa @ para elegir ventanas...",
    ],
    "账号密码待输入中": ["No login saved", "認証情報未設定", "Sin credenciales"],
    "AI · 防封稳定环境": ["AI Anti-Ban", "AI 安定環境", "IA Estable"],
    "站点 / 平台": ["Platform / Site", "サイト / プラットフォーム", "Sitio / Plataforma"],
    "账号与密码": ["Credentials", "ID・パスワード", "Credenciales"],

    // Status badges, Starter Profile Names, Starter Groups & Starter Tags
    "已关闭": ["Stopped", "停止中", "Detenido"],
    "已休眠": ["Sleeping", "休止中", "En reposo"],
    "已休眠省内存": ["Sleeping (0 MB)", "メモリ節約休止中", "En reposo (0 MB)"],
    "TikTok · 短视频主号": ["TikTok · Main Creator", "TikTok · メイン動画垢", "TikTok · Cuenta principal"],
    "X · 推文运营号": ["X · Official Feed", "X · 公式フィード", "X · Cuenta oficial"],
    "Instagram · 视觉种草号": ["Instagram · Visual Brand", "Instagram · ビジュアル垢", "Instagram · Marca visual"],
    "YouTube · 频道主号": ["YouTube · Main Channel", "YouTube · メインチャンネル", "YouTube · Canal principal"],
    "Facebook · 公共主页号": ["Facebook · Brand Page", "Facebook · 公式ページ", "Facebook · Página oficial"],
    "LinkedIn · B2B 品牌号": ["LinkedIn · B2B Brand", "LinkedIn · B2B ブランド", "LinkedIn · Marca B2B"],
    "Reddit · 社区口碑号": ["Reddit · Community", "Reddit · コミュニティ", "Reddit · Comunidad"],
    "Pinterest · 灵感图钉号": ["Pinterest · Inspiration", "Pinterest · インスピレーション", "Pinterest · Inspiración"],
    "Discord · 社群管理号": ["Discord · Server Admin", "Discord · サーバー管理", "Discord · Servidor"],
    "Telegram · 频道运营号": ["Telegram · Channel Ops", "Telegram · チャンネル運用", "Telegram · Canal"],
    "Gmail · 独立邮箱窗": ["Gmail · Dedicated Mail", "Gmail · 専用メール", "Gmail · Correo dedicado"],
    "社媒 · 矩阵主号": ["Social · Main Matrix", "SNS · メイン運用", "Social · Matriz principal"],
    "社媒 · 冷启动养号": ["Social · Warm-up", "SNS · ウォームアップ", "Social · Calentamiento"],
    "社媒 · 社群私域": ["Social · Community", "SNS · コミュニティ", "Social · Comunidad"],
    "电商 · 独立防关联店铺": ["E-Com · Isolated Stores", "EC · 分離ストア", "E-Com · Tiendas aisladas"],
    "采集 · 轮转号池": ["Scraper · Rotation Pool", "収集 · ローテーション枠", "Scraper · Pool rotativo"],
    "短视频": ["Short Video", "ショート動画", "Video corto"],
    "主号": ["Primary", "メイン", "Principal"],
    "推文": ["Posts", "ポスト", "Posts"],
    "资讯": ["News", "ニュース", "Noticias"],
    "图文": ["Carousel", "カルーセル", "Carrusel"],
    "长视频": ["Long-form", "長尺動画", "Video largo"],
    "公共主页": ["Page", "公式ページ", "Página"],
    "品牌": ["Brand", "ブランド", "Marca"],
    "职场": ["Business", "ビジネス", "Negocios"],
    "社区": ["Community", "コミュニティ", "Comunidad"],
    "图钉": ["Pins", "ピン", "Pines"],
    "视觉引流": ["Visual SEO", "ビジュアル集客", "Tráfico visual"],
    "社群": ["Server", "コミュニティ", "Comunidad"],
    "服务器": ["Guild", "サーバー", "Servidor"],
    "频道": ["Channel", "チャンネル", "Canal"],
    "私域": ["Subscribers", "購読者", "Suscriptores"],
    "防封稳态": ["Hardened", "BAN防止", "Protegido"],
    "纯净真机": ["Pure Native", "ネイティブ", "Nativo puro"],
    "微噪隔离": ["Subtle Noise", "微細ノイズ", "Ruido sutil"],
    "TikTok 短视频发布与日常运营环境": [
      "TikTok short-form publishing & daily operations profile",
      "TikTok ショート動画投稿・日常運用プロファイル",
      "Perfil de publicación y gestión diaria en TikTok",
    ],
    "X (Twitter) 推文发布与互动环境": [
      "X (Twitter) posting & engagement profile",
      "X (Twitter) 投稿・エンゲージメント運用プロファイル",
      "Perfil de publicación e interacción en X (Twitter)",
    ],
    "Instagram 图文轮播与 Reels 运营环境": [
      "Instagram carousel & Reels operations profile",
      "Instagram カルーセル・Reels 運用プロファイル",
      "Perfil de carruseles y Reels en Instagram",
    ],
    "YouTube 频道与 Shorts 创作环境": [
      "YouTube channel & Shorts studio profile",
      "YouTube チャンネル・Shorts 制作プロファイル",
      "Perfil de estudio para canal y Shorts de YouTube",
    ],
    "Facebook 公共主页与内容运营环境": [
      "Facebook brand page & content publishing profile",
      "Facebook ページ・コンテンツ運用プロファイル",
      "Perfil de página oficial y contenidos en Facebook",
    ],
    "LinkedIn 职场洞察与海外客户建联环境": [
      "LinkedIn B2B brand & outbound networking profile",
      "LinkedIn B2B ブランド・顧客開拓プロファイル",
      "Perfil B2B y networking profesional en LinkedIn",
    ],
    "Reddit 垂直 Subreddit 讨论与养号环境": [
      "Reddit niche community & karma warm-up profile",
      "Reddit コミュニティ参加・ウォームアップ環境",
      "Perfil de comunidades y calentamiento en Reddit",
    ],
    "Pinterest 视觉灵感与长尾搜索引流环境": [
      "Pinterest visual boards & search traffic profile",
      "Pinterest ボード運用・検索流入プロファイル",
      "Perfil de tableros visuales y tráfico en Pinterest",
    ],
    "Discord 官方服务器与粉丝社群管理环境": [
      "Discord official server & community management profile",
      "Discord 公式サーバー・コミュニティ管理環境",
      "Perfil de administración de servidor en Discord",
    ],
    "Telegram 订阅频道与群组广播环境": [
      "Telegram broadcast channel & group operations profile",
      "Telegram 配信チャンネル・グループ管理環境",
      "Perfil de canal y difusión en Telegram",
    ],
    "此刻，从哪一扇窗开始": ["Select a window or describe a task", "どのウィンドウから始めますか", "Elige una ventana para comenzar"],
    "暮色四合，彼岸正值白昼": ["Multi-window AI Studio Ready", "マルチウィンドウ AI 準備完了", "Estudio IA multi-ventana listo"],
    "午后好，风正顺，宜运行": ["Multi-window AI Studio Ready", "マルチウィンドウ AI 準備完了", "Estudio IA multi-ventana listo"],
    "晨光初照，万象更新": ["Multi-window AI Studio Ready", "マルチウィンドウ AI 準備完了", "Estudio IA multi-ventana listo"],
    "夜深人静，正宜自动化": ["Multi-window AI Studio Ready", "マルチウィンドウ AI 準備完了", "Estudio IA multi-ventana listo"],
    "已选多个平台：点击下方平台切换填写各自独立的账号、密码与 2FA（打开对应网站时按域名自动匹配填入）": [
      "Multiple platforms selected: click a tab below to store separate credentials & 2FA (auto-matched by domain).",
      "複数選択中：下のタブを切り替えて各サイトのID・パスワード・2FAを個別に保存できます。",
      "Múltiples plataformas: haz clic abajo para guardar credenciales y 2FA independientes por dominio.",
    ],
    "已设密码": ["Saved", "保存済", "Guardado"],
    "待填": ["Empty", "未入力", "Vacío"],
    "Fernet 本地加密存储账密与 2FA 动态码，支持绑定窗口一键填入": [
      "Fernet-encrypted local credentials & live 6-digit 2FA codes with 1-click biometric autofill",
      "Fernet 暗号化ローカル保管庫・リアルタイム6桁2FA・ワンクリック自動入力",
      "Credenciales cifradas localmente con Fernet, códigos 2FA en vivo y autocompletado",
    ],
    "搜索站点、账号或窗口…": ["Search site, account, or window…", "サイト・アカウント・ウィンドウを検索…", "Buscar sitio, cuenta o ventana…"],
    "管理住宅与 ISP 代理池，支持粘贴 curl 命令识别与出口归属地检测": [
      "Manage residential & ISP proxies with 1-click vendor curl parsing and exit GeoIP checks",
      "住宅・ISPプロキシ管理、curlコマンド一括解析と出口IP地域検証",
      "Gestiona proxies residenciales e ISP con análisis curl y verificación GeoIP",
    ],
    "代理总数": ["Total Proxies", "プロキシ総数", "Total de proxies"],
    "• 可连接": ["• Healthy", "• 接続可能", "• Activos"],
    "可连接": ["Healthy", "接続可能", "Activos"],
    "系统网络": ["System Net", "システム回線", "Red del sistema"],
    "未绑定代理的窗口默认跟随此出口": [
      "Default route for windows without a bound proxy",
      "プロキシ未設定ウィンドウの既定ルート",
      "Ruta predeterminada sin proxy vinculado",
    ],
    "搜索名称、地址或出口 IP…": ["Search name, host, or exit IP…", "名前・ホスト・出口IPを検索…", "Buscar nombre, host o IP…"],
    "全部协议": ["All Protocols", "全プロトコル", "Protocolos"],
  };

  // Additional full UI dictionaries for Portuguese (pt) and French (fr)
  const EXTRA_DICT = {
    pt: {
      "工作空间": "Espaço de trabalho",
      "自动化与系统": "Automação e sistema",
      "首页": "Início",
      "浏览器窗口": "Janelas",
      "分组管理": "Grupos",
      "代理 IP": "Proxies",
      "密码保险箱": "Cofre de senhas",
      "扩展中心": "Extensões",
      "定时任务": "Agendamentos",
      "操作日志": "Registros",
      "设置": "Configurações",
      "使用帮助": "Ajuda",
      "快速查找…": "Busca rápida…",
      "创建窗口": "Nova janela",
      "AI 中控": "Agente IA",
      "查看日志": "Ver registros",
      "全部窗口": "Todas as janelas",
      "保存设置": "Salvar configurações",
      "外观与语言": "Aparência e idioma",
      "外观模式": "Aparência",
      "切换控制面板的浅色与深色基础外观": "Alterne entre tema claro e escuro do painel",
      "浅色": "Claro",
      "深色": "Escuro",
      "强调色": "Cor de destaque",
      "主按钮、选中态与高亮元素的配色风格": "Cor para botões principais, seleção e destaques",
      "界面字体": "Fonte da interface",
      "切换控制台排版字体，不影响浏览器窗口字体指纹": "Apenas tipografia do painel; não afeta impressões digitais",
      "无衬线": "Sans",
      "系统原生": "Sistema",
      "衬线体": "Serif",
      "等宽体": "Mono",
      "字体大小": "Tamanho da fonte",
      "调整控制面板整体文字与控件缩放比例": "Ajuste a escala geral de texto e controles do painel",
      "小": "Pequeno",
      "标准": "Padrão",
      "大": "Grande",
      "界面语言": "Idioma da interface",
      "仅影响控制面板显示，不影响浏览器窗口指纹": "Apenas interface do painel; não afeta as impressões digitais",
      "用量统计": "Uso e limites",
      "实时统计": "Ao vivo",
      "窗口活动": "Atividade de janelas",
      "窗口启动次数": "Aberturas de janela",
      "模型与 Token 用量": "Modelos e Tokens",
      "Token 消耗": "Consumo de tokens",
      "跟踪一段时间内发送的模型调用与 Token 消耗趋势": "Acompanhe o consumo de modelos e tokens ao longo do tempo",
      "7 天": "7d",
      "30 天": "30d",
      "按窗口": "Por perfil",
      "按平台": "Por plataforma",
      "按模型": "Por modelo",
      "输入/输出": "Entrada/Saída",
      "并发与启动行为": "Concorrência e início",
      "代理与安全": "Proxy e segurança",
      "出口检测与防探测": "Checagem de IP e proteção",
      "出口检测地址": "URL de checagem de IP",
      "巡检间隔": "Intervalo",
      "分钟": "min",
      "推荐": "Recomendado",
      "开启后浏览器在后台静默运行，不弹出桌面窗口": "Executa navegadores em segundo plano sem abrir janelas",
      "代理连通性检测失败时阻止开窗，避免直连暴露真实 IP": "Bloqueia a abertura se o proxy falhar para evitar vazamento de IP",
      "巡检间隔设为 0 可关闭后台自动巡检": "Defina como 0 para desativar verificações em segundo plano",
      "Fernet 加密": "Cifrado Fernet",
      "审批模式": "Aprovação",
      "自动模式": "Semiautomático",
      "Solo 模式": "Modo Solo",
      "账号登录与内容发布均需人工确认": "Confirma antes de logins e publicações",
      "常规操作自动执行，仅最终发布前确认": "Execução automática; confirma apenas ao publicar",
      "全程自主并发执行，适合批量矩阵任务": "Execução autônoma em paralelo para tarefas em lote",
      "蓝色": "Azul",
      "绿色": "Verde",
      "紫色": "Roxo",
      "橙色": "Laranja",
      "红色": "Vermelho",
      "拉取模型": "Buscar modelos",
      "拉取中…": "Buscando…",
      "语音输入指令": "Entrada por voz",
      "语音输入": "Entrada por voz",
      "停止录音": "Parar gravação",
      "正在同步浏览器实时画面…": "Sincronizando tela do navegador…",
      "正在建立本地低延迟投屏通道": "Conectando transmissão local de baixa latência",
      "编辑标签": "Editar tags",
      "当前标签": "Tags atuais",
      "新增标签": "Nova tag",
      "已有标签（点击快速增删）": "Tags existentes (clique para alternar)",
      "暂未添加标签": "Sem tags",
      "收起": "Ocultar",
      "刷新": "Atualizar",
      "重置 Token": "Zerar tokens",
      "模型 Token 用量": "Uso de tokens de IA",
      "窗口使用次数": "Aberturas de janela",
      "今日开窗配额": "Cota diária",
      "模型明细": "Por modelo",
      "窗口排行": "Janelas mais usadas",
      "暂无模型调用记录": "Sem chamadas de modelo",
      "暂无窗口启动记录": "Sem aberturas registradas",
      "运行": "Execução",
      "代理": "Proxy",
      "数据": "Dados",
      "引擎": "Motor",
      "本地端口扫描防护": "Proteção contra varredura de portas",
      "开启（推荐）": "Ativado (Recomendado)",
      "关闭": "Desativado",
      "放行本地端口（可选）": "Portas locais permitidas (opcional)",
      "Fernet 本地加密凭证库，支持一窗多站账号密码、实时 6 位 2FA 验证码与一键生物特征填入": "Cofre local criptografado com Fernet: vários logins por janela, 2FA ao vivo e preenchimento automático",
      "从窗口同步": "Sincronizar janelas",
      "新增凭证": "Nova credencial",
      "编辑凭证": "Editar credencial",
      "站点 / 名称": "Site / Nome",
      "账号": "Conta",
      "绑定窗口": "Janela vinculada",
      "2FA 验证码": "Código 2FA",
      "操作": "Ações",
      "复制密码": "Copiar senha",
      "填入": "Preencher",
      "编辑": "Editar",
      "删除": "Excluir",
      "保存": "Salvar",
      "取消": "Cancelar",
      "生成强密码": "Gerar senha",
      "密码保险箱暂无凭证": "O cofre está vazio",
      "所有密码与 2FA 密钥均经 Fernet 加密保存在本机，支持一窗多站管理与一键填入": "Todas as senhas e chaves 2FA são criptografadas localmente com Fernet",
      "快捷模板": "Modelos rápidos",
      "早间开窗": "Abertura matinal",
      "静默养号": "Aquecimento",
      "夜间休眠": "Suspensão noturna",
      "还没有安装扩展": "Nenhuma extensão instalada",
      "Android 手机（移动触控模拟）": "Celular Android (Móvel)",
      "iPhone iOS（移动触控模拟）": "iPhone iOS (Móvel)",
      "一键生成 / 换一套": "Gerar / Trocar",
      "指纹设置": "Impressão digital",
      "代理设置": "Proxy",
      "基本信息": "Informações básicas",
      "社媒与账号": "Redes e contas",
      "运行参数、代理检测与数据管理": "Parâmetros, verificação de proxy e gerenciamento de dados",
      "管理独立浏览器环境、代理与登录状态": "Gerencie perfis isolados, proxies e sessões",
      "打开": "Abrir",
      "审批模式": "Aprovação",
      "自动模式": "Automático",
      "Solo模式": "Modo Solo",
    },
    fr: {
      "工作空间": "Espace de travail",
      "自动化与系统": "Automatisation et système",
      "首页": "Accueil",
      "浏览器窗口": "Fenêtres",
      "分组管理": "Groupes",
      "代理 IP": "Proxies",
      "密码保险箱": "Coffre-fort",
      "扩展中心": "Extensions",
      "定时任务": "Planification",
      "操作日志": "Journaux",
      "设置": "Paramètres",
      "使用帮助": "Aide",
      "快速查找…": "Recherche rapide…",
      "创建窗口": "Nouvelle fenêtre",
      "AI 中控": "Agent IA",
      "查看日志": "Voir les journaux",
      "全部窗口": "Toutes les fenêtres",
      "保存设置": "Enregistrer",
      "外观与语言": "Apparence et langue",
      "外观模式": "Apparence",
      "切换控制面板的浅色与深色基础外观": "Basculer entre les thèmes clair et sombre du panneau",
      "浅色": "Clair",
      "深色": "Sombre",
      "强调色": "Couleur d'accent",
      "主按钮、选中态与高亮元素的配色风格": "Couleur des boutons principaux, sélections et accents",
      "界面字体": "Police d'interface",
      "切换控制台排版字体，不影响浏览器窗口字体指纹": "Typographie du panneau uniquement ; sans effet sur l'empreinte",
      "无衬线": "Sans",
      "系统原生": "Système",
      "衬线体": "Serif",
      "等宽体": "Mono",
      "字体大小": "Taille de police",
      "调整控制面板整体文字与控件缩放比例": "Ajuster l'échelle globale du texte et des contrôles",
      "小": "Petit",
      "标准": "Standard",
      "大": "Grand",
      "界面语言": "Langue de l'interface",
      "仅影响控制面板显示，不影响浏览器窗口指纹": "Interface du panneau uniquement ; sans impact sur l'empreinte",
      "用量统计": "Utilisation et quotas",
      "实时统计": "En direct",
      "窗口活动": "Activité des fenêtres",
      "窗口启动次数": "Lancements de fenêtres",
      "模型与 Token 用量": "Modèles et Tokens",
      "Token 消耗": "Consommation de tokens",
      "跟踪一段时间内发送的模型调用与 Token 消耗趋势": "Suivez les appels de modèles et la consommation de tokens",
      "7 天": "7j",
      "30 天": "30j",
      "按窗口": "Par profil",
      "按平台": "Par plateforme",
      "按模型": "Par modèle",
      "输入/输出": "Entrée/Sortie",
      "并发与启动行为": "Concurrence et lancement",
      "代理与安全": "Proxy et sécurité",
      "出口检测与防探测": "Vérification IP et protection",
      "出口检测地址": "URL de vérification IP",
      "巡检间隔": "Intervalle",
      "分钟": "min",
      "推荐": "Recommandé",
      "开启后浏览器在后台静默运行，不弹出桌面窗口": "Exécute les navigateurs en arrière-plan sans fenêtre",
      "代理连通性检测失败时阻止开窗，避免直连暴露真实 IP": "Bloque le lancement si le proxy échoue pour éviter toute fuite d'IP",
      "巡检间隔设为 0 可关闭后台自动巡检": "Définissez sur 0 pour désactiver les vérifications automatiques",
      "Fernet 加密": "Chiffrement Fernet",
      "审批模式": "Approbation",
      "自动模式": "Semi-auto",
      "Solo 模式": "Mode Solo",
      "账号登录与内容发布均需人工确认": "Confirmation avant connexion et publication",
      "常规操作自动执行，仅最终发布前确认": "Exécution auto ; confirmation avant publication",
      "全程自主并发执行，适合批量矩阵任务": "Exécution autonome en parallèle pour les tâches en lot",
      "蓝色": "Bleu",
      "绿色": "Vert",
      "紫色": "Violet",
      "橙色": "Orange",
      "红色": "Rouge",
      "拉取模型": "Récupérer",
      "拉取中…": "Récupération…",
      "语音输入指令": "Saisie vocale",
      "语音输入": "Saisie vocale",
      "停止录音": "Arrêter l'enregistrement",
      "正在同步浏览器实时画面…": "Synchronisation de l'écran du navigateur…",
      "正在建立本地低延迟投屏通道": "Connexion du flux local à faible latence",
      "编辑标签": "Modifier les tags",
      "当前标签": "Tags actuels",
      "新增标签": "Ajouter un tag",
      "已有标签（点击快速增删）": "Tags existants (cliquer pour basculer)",
      "暂未添加标签": "Aucun tag",
      "收起": "Masquer",
      "刷新": "Actualiser",
      "重置 Token": "Réinitialiser",
      "模型 Token 用量": "Tokens IA utilisés",
      "窗口使用次数": "Lancements de fenêtres",
      "今日开窗配额": "Quota quotidien",
      "模型明细": "Par modèle",
      "窗口排行": "Fenêtres les plus utilisées",
      "暂无模型调用记录": "Aucun appel de modèle",
      "暂无窗口启动记录": "Aucun lancement enregistré",
      "运行": "Exécution",
      "代理": "Proxy",
      "数据": "Données",
      "引擎": "Moteur",
      "本地端口扫描防护": "Protection contre le scan de ports",
      "开启（推荐）": "Activé (Recommandé)",
      "关闭": "Désactivé",
      "放行本地端口（可选）": "Ports locaux autorisés (optionnel)",
      "Fernet 本地加密凭证库，支持一窗多站账号密码、实时 6 位 2FA 验证码与一键生物特征填入": "Coffre local chiffré Fernet : multi-comptes par fenêtre, codes 2FA en direct et remplissage automatique",
      "从窗口同步": "Synchroniser",
      "新增凭证": "Nouvel identifiant",
      "编辑凭证": "Modifier l'identifiant",
      "站点 / 名称": "Site / Nom",
      "账号": "Compte",
      "绑定窗口": "Fenêtre liée",
      "2FA 验证码": "Code 2FA",
      "操作": "Actions",
      "复制密码": "Copier mot de passe",
      "填入": "Remplir",
      "编辑": "Modifier",
      "删除": "Supprimer",
      "保存": "Enregistrer",
      "取消": "Annuler",
      "生成强密码": "Générer",
      "密码保险箱暂无凭证": "Le coffre-fort est vide",
      "所有密码与 2FA 密钥均经 Fernet 加密保存在本机，支持一窗多站管理与一键填入": "Tous les mots de passe et clés 2FA sont chiffrés localement avec Fernet",
      "快捷模板": "Modèles rapides",
      "早间开窗": "Ouverture matinale",
      "静默养号": "Échauffement",
      "夜间休眠": "Veille nocturne",
      "还没有安装扩展": "Aucune extension installée",
      "Android 手机（移动触控模拟）": "Téléphone Android (Mobile)",
      "iPhone iOS（移动触控模拟）": "iPhone iOS (Mobile)",
      "一键生成 / 换一套": "Générer / Changer",
      "指纹设置": "Empreinte",
      "代理设置": "Proxy",
      "基本信息": "Informations",
      "社媒与账号": "Réseaux et comptes",
      "运行参数、代理检测与数据管理": "Paramètres d'exécution, vérification proxy et sauvegarde",
      "管理独立浏览器环境、代理与登录状态": "Gérez vos profils isolés, proxies et sessions",
      "打开": "Ouvrir",
      "审批模式": "Approbation",
      "自动模式": "Automatique",
      "Solo模式": "Mode Solo",
    },
  };

  // Dynamic regex patterns for counters & compound strings
  const PATTERNS = [
    {
      re: /^共\s*(\d+)\s*条$/,
      en: (_, n) => `${n} items`,
      ja: (_, n) => `全 ${n} 件`,
      es: (_, n) => `${n} elementos`,
      pt: (_, n) => `${n} itens`,
      fr: (_, n) => `${n} éléments`,
    },
    {
      re: /^已选\s*(\d+)\s*个$/,
      en: (_, n) => `${n} selected`,
      ja: (_, n) => `${n} 件選択`,
      es: (_, n) => `${n} seleccionados`,
      pt: (_, n) => `${n} selecionados`,
      fr: (_, n) => `${n} sélectionnés`,
    },
    {
      re: /^共\s*(\d+)\s*个窗口$/,
      en: (_, n) => `${n} windows`,
      ja: (_, n) => `${n} ウィンドウ`,
      es: (_, n) => `${n} ventanas`,
      pt: (_, n) => `${n} janelas`,
      fr: (_, n) => `${n} fenêtres`,
    },
    {
      re: /^共\s*(\d+)\s*条记录$/,
      en: (_, n) => `${n} records`,
      ja: (_, n) => `${n} 件の記録`,
      es: (_, n) => `${n} registros`,
      pt: (_, n) => `${n} registros`,
      fr: (_, n) => `${n} entrées`,
    },
    {
      re: /^驻留\s*(\d+\/\d+)\s*·\s*休眠\s*(\d+)$/,
      en: (_, a, s) => `Active ${a} · Idle ${s}`,
      ja: (_, a, s) => `常驻 ${a} · 休止 ${s}`,
      es: (_, a, s) => `Activas ${a} · Inactivas ${s}`,
      pt: (_, a, s) => `Ativas ${a} · Inativas ${s}`,
      fr: (_, a, s) => `Actives ${a} · Veille ${s}`,
    },
    {
      re: /^(\d+)\s*窗口$/,
      en: (_, n) => `${n} win`,
      ja: (_, n) => `${n} 窓`,
      es: (_, n) => `${n} vent.`,
      pt: (_, n) => `${n} jan.`,
      fr: (_, n) => `${n} fen.`,
    },
    {
      re: /^余量\s*(\d+)$/,
      en: (_, n) => `${n} free`,
      ja: (_, n) => `残り ${n}`,
      es: (_, n) => `${n} libres`,
      pt: (_, n) => `${n} livres`,
      fr: (_, n) => `${n} libres`,
    },
    {
      re: /^(\d+%)\s*负载$/,
      en: (_, p) => `${p} load`,
      ja: (_, p) => `負荷 ${p}`,
      es: (_, p) => `${p} carga`,
      pt: (_, p) => `${p} carga`,
      fr: (_, p) => `${p} charge`,
    },
    {
      re: /^(\d+)\s*国出口\s*·\s*(.+)$/,
      en: (_, n, ms) => `${n} regions · ${ms}`,
      ja: (_, n, ms) => `${n} 地域 · ${ms}`,
      es: (_, n, ms) => `${n} regiones · ${ms}`,
      pt: (_, n, ms) => `${n} regiões · ${ms}`,
      fr: (_, n, ms) => `${n} régions · ${ms}`,
    },
    {
      re: /^\/\s*(\d+)\s*可用$/,
      en: (_, n) => `/ ${n} ok`,
      ja: (_, n) => `/ ${n} 正常`,
      es: (_, n) => `/ ${n} ok`,
      pt: (_, n) => `/ ${n} ok`,
      fr: (_, n) => `/ ${n} ok`,
    },
    {
      re: /^(.+)\s*·\s*登录账号 \/ 邮箱 \/ 手机$/,
      en: (_, p) => `${p} · Username / Email / Phone`,
      ja: (_, p) => `${p} · ログインID / メール`,
      es: (_, p) => `${p} · Usuario / Correo`,
      pt: (_, p) => `${p} · Usuário / E-mail`,
      fr: (_, p) => `${p} · Identifiant / E-mail`,
    },
    {
      re: /^(.+)\s*·\s*登录密码（Fernet 本地加密保存）$/,
      en: (_, p) => `${p} · Password (Local Fernet Encrypted)`,
      ja: (_, p) => `${p} · パスワード（Fernet 暗号化）`,
      es: (_, p) => `${p} · Contraseña (Fernet local)`,
      pt: (_, p) => `${p} · Senha (Fernet local)`,
      fr: (_, p) => `${p} · Mot de passe (Fernet local)`,
    },
    {
      re: /^(.+)\s*·\s*2FA 密钥（Base32 或 otpauth:\/\/ 链接）$/,
      en: (_, p) => `${p} · 2FA Secret (Base32 or otpauth://)`,
      ja: (_, p) => `${p} · 2FA シークレット`,
      es: (_, p) => `${p} · Clave 2FA (Base32)`,
      pt: (_, p) => `${p} · Chave 2FA (Base32)`,
      fr: (_, p) => `${p} · Clé 2FA (Base32)`,
    },
    {
      re: /^(.*?)[\u4e00-\u9fa5]+\(([A-Z]{2})\)(.*)$/,
      en: (_, pre, cc, post) => `${pre}${cc}${post}`,
      ja: (_, pre, cc, post) => `${pre}${cc}${post}`,
      es: (_, pre, cc, post) => `${pre}${cc}${post}`,
      pt: (_, pre, cc, post) => `${pre}${cc}${post}`,
      fr: (_, pre, cc, post) => `${pre}${cc}${post}`,
    },
    {
      re: /^(.+?)\s*系统网络$/,
      en: (_, pre) => `${pre} System Net`,
      ja: (_, pre) => `${pre} システム回線`,
      es: (_, pre) => `${pre} Red local`,
      pt: (_, pre) => `${pre} Rede local`,
      fr: (_, pre) => `${pre} Réseau local`,
    },
    {
      re: /^已休眠\s*·\s*(\d+)页$/,
      en: (_, n) => `Sleeping · ${n} tabs`,
      ja: (_, n) => `休止中 · ${n}タブ`,
      es: (_, n) => `En reposo · ${n} pest.`,
      pt: (_, n) => `Em repouso · ${n} abas`,
      fr: (_, n) => `En veille · ${n} onglets`,
    },
    {
      re: /^(.+?)\s*·\s*防封稳定窗$/,
      en: (_, p) => `${p} · Stable Window`,
      ja: (_, p) => `${p} · 安定ウィンドウ`,
      es: (_, p) => `${p} · Ventana estable`,
      pt: (_, p) => `${p} · Janela estável`,
      fr: (_, p) => `${p} · Fenêtre stable`,
    },
    {
      re: /^(.+?)\s*·\s*([A-Z]{2})\s*店$/,
      en: (_, p, reg) => `${p} · ${reg} Store`,
      ja: (_, p, reg) => `${p} · ${reg} ストア`,
      es: (_, p, reg) => `${p} · Tienda ${reg}`,
      pt: (_, p, reg) => `${p} · Loja ${reg}`,
      fr: (_, p, reg) => `${p} · Boutique ${reg}`,
    },
    {
      re: /^(.+?)\s*密码待输入$/,
      en: (_, pre) => `${pre} pending`,
      ja: (_, pre) => `${pre} 未入力`,
      es: (_, pre) => `${pre} pendiente`,
      pt: (_, pre) => `${pre} pendente`,
      fr: (_, pre) => `${pre} en attente`,
    },
    {
      re: /^(.+)\s*·\s*Moltskin$/,
      en: (_, left) => `${translateText(left.trim(), "en")} · Moltskin`,
      ja: (_, left) => `${translateText(left.trim(), "ja")} · Moltskin`,
      es: (_, left) => `${translateText(left.trim(), "es")} · Moltskin`,
      pt: (_, left) => `${translateText(left.trim(), "pt")} · Moltskin`,
      fr: (_, left) => `${translateText(left.trim(), "fr")} · Moltskin`,
    },
  ];

  const LANG_INDEX = { en: 0, ja: 1, es: 2 };
  const origText = new WeakMap();
  const origAttrs = new WeakMap();
  const ATTRS = ["placeholder", "title", "aria-label"];

  let currentLang = "zh-CN";
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved && SUPPORTED_CODES.has(saved)) currentLang = saved;
  } catch (_) {}

  function translateText(src, lang) {
    if (!src || lang === "zh-CN") return src;
    const trimmed = src.trim();
    if (!trimmed) return src;

    if (EXTRA_DICT[lang]) {
      const extraHit = EXTRA_DICT[lang][trimmed];
      if (extraHit) return src.replace(trimmed, extraHit);
      // Graceful fallback to English for secondary labels not in EXTRA_DICT
      const enHit = DICT[trimmed] && DICT[trimmed][0];
      if (enHit) return src.replace(trimmed, enHit);
    } else {
      const idx = LANG_INDEX[lang];
      if (idx === undefined) return src;
      const hit = DICT[trimmed];
      if (hit && hit[idx]) {
        return src.replace(trimmed, hit[idx]);
      }
    }
    for (let i = 0; i < PATTERNS.length; i++) {
      const p = PATTERNS[i];
      const m = trimmed.match(p.re);
      if (m && p[lang]) {
        return src.replace(trimmed, p[lang](...m));
      }
    }
    return src;
  }

  function isSkippedNode(el) {
    if (!el || el.nodeType !== 1) return false;
    const tag = el.tagName;
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "CODE" || tag === "PRE" || tag === "SVG") {
      return true;
    }
    if (el.getAttribute("translate") === "no" || el.hasAttribute("data-no-i18n")) {
      return true;
    }
    if (el.classList && (
      el.classList.contains("agent-msg-text") ||
      el.classList.contains("chat-msg-body") ||
      el.classList.contains("profile-name-cell") ||
      el.classList.contains("mono-val")
    )) {
      return true;
    }
    return false;
  }

  function applyToTree(root) {
    if (!root) return;
    const lang = currentLang;

    // 1. Text nodes
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, {
      acceptNode(node) {
        if (!node.nodeValue || !node.nodeValue.trim()) return NodeFilter.FILTER_REJECT;
        let p = node.parentElement;
        while (p && p !== root.parentElement) {
          if (p.tagName === "TEXTAREA" || isSkippedNode(p)) return NodeFilter.FILTER_REJECT;
          p = p.parentElement;
        }
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    let node;
    while ((node = walker.nextNode())) {
      let base = origText.get(node);
      if (base === undefined) {
        base = node.nodeValue;
        origText.set(node, base);
      }
      const trimmedBase = base.trim();
      const next = lang === "zh-CN"
        ? base
        : (trimmedBase === "页" && lang !== "ja" ? "" : translateText(base, lang));
      if (node.nodeValue !== next) {
        node.nodeValue = next;
      }
    }

    // 2. Attributes (placeholder, title, aria-label)
    const els = root.querySelectorAll ? root.querySelectorAll("[placeholder],[title],[aria-label]") : [];
    for (let i = 0; i < els.length; i++) {
      const el = els[i];
      if (isSkippedNode(el)) continue;
      let saved = origAttrs.get(el);
      if (!saved) {
        saved = {};
        origAttrs.set(el, saved);
      }
      for (let j = 0; j < ATTRS.length; j++) {
        const attr = ATTRS[j];
        if (!el.hasAttribute(attr)) continue;
        if (saved[attr] === undefined) {
          saved[attr] = el.getAttribute(attr);
        }
        const baseVal = saved[attr];
        const nextVal = lang === "zh-CN" ? baseVal : translateText(baseVal, lang);
        if (el.getAttribute(attr) !== nextVal) {
          el.setAttribute(attr, nextVal);
        }
      }
    }
  }

  let applyScheduled = false;
  function scheduleApply() {
    if (applyScheduled) return;
    applyScheduled = true;
    requestAnimationFrame(() => {
      applyScheduled = false;
      applyAll();
    });
  }

  function syncSelectors() {
    const selects = document.querySelectorAll(".ui-lang-select");
    for (let i = 0; i < selects.length; i++) {
      if (selects[i].value !== currentLang) {
        selects[i].value = currentLang;
      }
    }
  }

  let origDocTitle = "";
  function applyAll() {
    document.documentElement.lang = currentLang;
    if (!origDocTitle && document.title) origDocTitle = document.title;
    if (origDocTitle) {
      document.title = currentLang === "zh-CN" ? origDocTitle : translateText(origDocTitle, currentLang);
    }
    if (document.body) {
      applyToTree(document.body);
    }
    syncSelectors();
  }

  function setLang(lang) {
    if (!SUPPORTED_CODES.has(lang)) return;
    currentLang = lang;
    try {
      localStorage.setItem(STORAGE_KEY, lang);
    } catch (_) {}
    applyAll();
    window.dispatchEvent(new CustomEvent("moltskin:langchange", { detail: { lang } }));
  }

  const MODE_STORAGE_KEY = "moltskin_ui_mode";
  const ACCENT_STORAGE_KEY = "moltskin_ui_accent";
  const FONT_STORAGE_KEY = "moltskin_ui_font";
  const FONTSIZE_STORAGE_KEY = "moltskin_ui_font_size";
  const MODES = new Set(["light", "dark"]);
  const ACCENTS = new Set(["blue", "emerald", "violet", "amber", "rose"]);
  const FONTS = new Set(["sans", "system", "serif", "mono"]);
  const FONTSIZES = new Set(["sm", "md", "lg"]);

  let currentMode = "light";
  let currentAccent = "blue";
  let currentFont = "sans";
  let currentFontSize = "md";
  try {
    const legacy = localStorage.getItem("moltskin_ui_theme");
    const savedMode = localStorage.getItem(MODE_STORAGE_KEY);
    const savedAccent = localStorage.getItem(ACCENT_STORAGE_KEY);
    const savedFont = localStorage.getItem(FONT_STORAGE_KEY);
    const savedSize = localStorage.getItem(FONTSIZE_STORAGE_KEY);
    if (savedMode && MODES.has(savedMode)) currentMode = savedMode;
    else if (legacy === "obsidian") currentMode = "dark";
    if (savedAccent && ACCENTS.has(savedAccent)) currentAccent = savedAccent;
    else if (legacy && ACCENTS.has(legacy)) currentAccent = legacy;
    if (savedFont && FONTS.has(savedFont)) currentFont = savedFont;
    if (savedSize && FONTSIZES.has(savedSize)) currentFontSize = savedSize;
  } catch (_) {}

  function syncToggleButtons(attr, value) {
    const btns = document.querySelectorAll(`[${attr}]`);
    for (let i = 0; i < btns.length; i++) {
      const isActive = btns[i].getAttribute(attr) === value;
      btns[i].classList.toggle("active", isActive);
      btns[i].setAttribute("aria-checked", isActive ? "true" : "false");
    }
  }

  function applyAppearance() {
    if (currentMode === "dark") {
      document.documentElement.setAttribute("data-mode", "dark");
    } else {
      document.documentElement.removeAttribute("data-mode");
    }
    if (currentAccent === "blue") {
      document.documentElement.removeAttribute("data-accent");
    } else {
      document.documentElement.setAttribute("data-accent", currentAccent);
    }
    if (currentFont === "sans") {
      document.documentElement.removeAttribute("data-font");
    } else {
      document.documentElement.setAttribute("data-font", currentFont);
    }
    if (currentFontSize === "md") {
      document.documentElement.removeAttribute("data-font-size");
    } else {
      document.documentElement.setAttribute("data-font-size", currentFontSize);
    }
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute("content", currentMode === "dark" ? "#0f141c" : "#f5f7fb");
    syncToggleButtons("data-mode-choice", currentMode);
    syncToggleButtons("data-accent-choice", currentAccent);
    syncToggleButtons("data-font-choice", currentFont);
    syncToggleButtons("data-fontsize-choice", currentFontSize);
  }

  function setMode(mode) {
    if (!MODES.has(mode)) return;
    currentMode = mode;
    try { localStorage.setItem(MODE_STORAGE_KEY, mode); } catch (_) {}
    applyAppearance();
  }

  function setAccent(accent) {
    if (!ACCENTS.has(accent)) return;
    currentAccent = accent;
    try { localStorage.setItem(ACCENT_STORAGE_KEY, accent); } catch (_) {}
    applyAppearance();
  }

  function setFont(font) {
    if (!FONTS.has(font)) return;
    currentFont = font;
    try { localStorage.setItem(FONT_STORAGE_KEY, font); } catch (_) {}
    applyAppearance();
  }

  function setFontSize(size) {
    if (!FONTSIZES.has(size)) return;
    currentFontSize = size;
    try { localStorage.setItem(FONTSIZE_STORAGE_KEY, size); } catch (_) {}
    applyAppearance();
  }

  // Codex-style Usage & Quota loader
  function fmtNum(n) {
    const v = Number(n || 0);
    if (v >= 1000000) return (v / 1000000).toFixed(2).replace(/\.?0+$/, "") + "M";
    if (v >= 10000) return (v / 1000).toFixed(1).replace(/\.0$/, "") + "K";
    return v.toLocaleString();
  }

  const CX_COLORS = ["#4f8ff7", "#f59e0b", "#22c55e", "#ec4899", "#a855f7", "#14b8a6"];
  let usageDays = 7;
  let winGroup = "profile";
  let tokGroup = "model";

  function usageLabels() {
    if (currentLang === "en") {
      return {
        today: "Today", input: "Input Tokens", output: "Output Tokens", calls: "calls",
        running: "Active", launches: "runs", updatedPrefix: "Updated",
        winSub: "Track browser profile launches and distribution over time.",
        noData: "No activity in this range",
      };
    }
    if (currentLang === "ja") {
      return {
        today: "本日", input: "入力トークン", output: "出力トークン", calls: "回",
        running: "起動中", launches: "回", updatedPrefix: "更新",
        winSub: "期間ごとのプロファイル起動回数と分布を確認できます。",
        noData: "この期間の記録なし",
      };
    }
    if (currentLang === "es") {
      return {
        today: "Hoy", input: "Tokens entrada", output: "Tokens salida", calls: "llamadas",
        running: "Activas", launches: "usos", updatedPrefix: "Actualizado",
        winSub: "Consulta los inicios y la distribución de entornos en el tiempo.",
        noData: "Sin actividad en este periodo",
      };
    }
    if (currentLang === "pt") {
      return {
        today: "Hoje", input: "Tokens entrada", output: "Tokens saída", calls: "chamadas",
        running: "Ativas", launches: "usos", updatedPrefix: "Atualizado",
        winSub: "Veja os lançamentos e a distribuição de ambientes ao longo do tempo.",
        noData: "Sem atividade neste período",
      };
    }
    if (currentLang === "fr") {
      return {
        today: "Aujourd'hui", input: "Tokens entrée", output: "Tokens sortie", calls: "appels",
        running: "Actives", launches: "fois", updatedPrefix: "Mis à jour",
        winSub: "Consultez les lancements et la répartition des profils sur la période.",
        noData: "Aucune activité sur cette période",
      };
    }
    return {
      today: "今日", input: "输入 Token", output: "输出 Token", calls: "次调用",
      running: "运行中", launches: "次", updatedPrefix: "更新于",
      winSub: "查看一段时间内各环境的启动频次与分布。",
      noData: "该时间段暂无记录",
    };
  }

  function fmtShortDate(isoDate) {
    if (!isoDate || isoDate.length < 10) return isoDate || "";
    const m = parseInt(isoDate.slice(5, 7), 10);
    const d = parseInt(isoDate.slice(8, 10), 10);
    if (currentLang === "zh-CN" || currentLang === "ja") return `${m}月${d}日`;
    const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
    return `${months[Math.max(0, m - 1)]} ${d}`;
  }

  function fmtSlashDate(isoDate) {
    if (!isoDate || isoDate.length < 10) return isoDate || "";
    return `${isoDate.slice(0, 4)}/${parseInt(isoDate.slice(5, 7), 10)}/${parseInt(isoDate.slice(8, 10), 10)}`;
  }

  function fmtUpdatedUtc(isoTs) {
    if (!isoTs || isoTs.length < 16) return "";
    return `${fmtShortDate(isoTs.slice(0, 10))} UTC ${isoTs.slice(11, 16)}`;
  }

  function niceMax(rawMax) {
    if (!rawMax || rawMax <= 0) return 3;
    if (rawMax <= 3) return 3;
    const exp = Math.pow(10, Math.floor(Math.log10(rawMax)));
    const frac = rawMax / exp;
    let nice = 1;
    if (frac <= 1.2) nice = 1.2;
    else if (frac <= 1.5) nice = 1.5;
    else if (frac <= 2) nice = 2;
    else if (frac <= 3) nice = 3;
    else if (frac <= 5) nice = 5;
    else if (frac <= 7.5) nice = 7.5;
    else nice = 10;
    const top = Math.ceil((nice * exp) / 3) * 3;
    return Math.max(3, top);
  }

  function svgEl(tag, attrs) {
    const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
    if (attrs) {
      Object.keys(attrs).forEach((k) => el.setAttribute(k, String(attrs[k])));
    }
    return el;
  }

  function showChartTooltip(ttEl, wrapEl, clientX, dateStr, items, unit) {
    if (!ttEl || !wrapEl) return;
    ttEl.textContent = "";
    const dEl = document.createElement("div");
    dEl.className = "cx-tt-date";
    dEl.textContent = fmtShortDate(dateStr);
    ttEl.appendChild(dEl);
    items.forEach((it) => {
      const row = document.createElement("div");
      row.className = "cx-tt-row";
      const nm = document.createElement("span");
      nm.className = "cx-tt-name";
      const dot = document.createElement("span");
      dot.className = "cx-tt-dot";
      dot.style.background = it.color;
      nm.append(dot, document.createTextNode(it.label));
      const val = document.createElement("span");
      val.className = "cx-tt-val";
      val.textContent = unit ? `${fmtNum(it.value)} ${unit}` : fmtNum(it.value);
      row.append(nm, val);
      ttEl.appendChild(row);
    });
    const rect = wrapEl.getBoundingClientRect();
    let left = clientX - rect.left + 14;
    if (left + 185 > rect.width) left = Math.max(8, clientX - rect.left - 190);
    ttEl.style.left = `${left}px`;
    ttEl.classList.add("show");
  }

  function renderStackedBarChart(svg, ttEl, wrapEl, dates, series, unit) {
    if (!svg) return;
    svg.textContent = "";
    const W = 760, H = 176, padL = 38, padR = 14, padT = 12, padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const n = Math.max(1, dates.length);

    const dayTotals = dates.map((_, i) => series.reduce((s, ser) => s + Number((ser.values || [])[i] || 0), 0));
    const maxVal = niceMax(Math.max(0, ...dayTotals));

    // Horizontal gridlines & Y ticks
    for (let t = 0; t <= 3; t++) {
      const v = Math.round((maxVal * t) / 3);
      const y = padT + plotH - (plotH * t) / 3;
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, class: "cx-grid-line" }));
      const txt = svgEl("text", { x: padL - 8, y: y + 4, "text-anchor": "end", class: "cx-axis-text" });
      txt.textContent = fmtNum(v);
      svg.appendChild(txt);
    }

    const slotW = plotW / n;
    const barW = Math.max(8, Math.min(n > 10 ? 14 : 32, slotW * 0.56));

    dates.forEach((d, i) => {
      const cx = padL + slotW * (i + 0.5);
      const bx = cx - barW / 2;

      // Hover hit column
      const band = svgEl("rect", { x: padL + slotW * i, y: padT, width: slotW, height: plotH, class: "cx-hover-band" });
      const activeItems = series
        .map((ser, si) => ({ label: ser.label, color: CX_COLORS[si % CX_COLORS.length], value: Number((ser.values || [])[i] || 0) }))
        .filter((x) => x.value > 0);
      band.addEventListener("mousemove", (ev) => {
        const list = activeItems.length ? activeItems : [{ label: unit || "Total", color: CX_COLORS[0], value: 0 }];
        showChartTooltip(ttEl, wrapEl, ev.clientX, d, list, unit);
      });
      band.addEventListener("mouseleave", () => { if (ttEl) ttEl.classList.remove("show"); });
      svg.appendChild(band);

      let accH = 0;
      const nonZero = series
        .map((ser, si) => ({ val: Number((ser.values || [])[i] || 0), color: CX_COLORS[si % CX_COLORS.length] }))
        .filter((s) => s.val > 0);

      nonZero.forEach((seg, idx) => {
        const segH = Math.max(2, (seg.val / maxVal) * plotH);
        const y = padT + plotH - accH - segH;
        const isTop = idx === nonZero.length - 1;
        svg.appendChild(svgEl("rect", {
          x: bx, y, width: barW, height: Math.max(1.5, segH - (isTop ? 0 : 1)),
          rx: isTop ? 3 : 1, ry: isTop ? 3 : 1,
          fill: seg.color, opacity: "0.88", "pointer-events": "none",
        }));
        accH += segH;
      });
    });

    // X-axis labels: start, mid, end
    const tickIndices = n >= 3 ? [0, Math.floor((n - 1) / 2), n - 1] : [0, n - 1];
    tickIndices.forEach((idx, pos) => {
      const x = padL + slotW * (idx + 0.5);
      const anchor = pos === 0 ? "start" : (pos === tickIndices.length - 1 ? "end" : "middle");
      const tx = pos === 0 ? padL : (pos === tickIndices.length - 1 ? W - padR : x);
      const txt = svgEl("text", { x: tx, y: H - 6, "text-anchor": anchor, class: "cx-axis-text" });
      txt.textContent = fmtShortDate(dates[idx]);
      svg.appendChild(txt);
    });
  }

  function renderMultiLineChart(svg, ttEl, wrapEl, dates, series) {
    if (!svg) return;
    svg.textContent = "";
    const W = 760, H = 176, padL = 38, padR = 14, padT = 12, padB = 26;
    const plotW = W - padL - padR;
    const plotH = H - padT - padB;
    const n = Math.max(1, dates.length);

    let rawMax = 0;
    series.forEach((ser) => {
      (ser.values || []).forEach((v) => { if (Number(v || 0) > rawMax) rawMax = Number(v || 0); });
    });
    const maxVal = niceMax(rawMax);

    for (let t = 0; t <= 3; t++) {
      const v = Math.round((maxVal * t) / 3);
      const y = padT + plotH - (plotH * t) / 3;
      svg.appendChild(svgEl("line", { x1: padL, y1: y, x2: W - padR, y2: y, class: "cx-grid-line" }));
      const txt = svgEl("text", { x: padL - 8, y: y + 4, "text-anchor": "end", class: "cx-axis-text" });
      txt.textContent = fmtNum(v);
      svg.appendChild(txt);
    }

    const xAt = (i) => (n <= 1 ? padL + plotW / 2 : padL + (plotW * i) / (n - 1));
    const yAt = (v) => padT + plotH - (Math.min(maxVal, Math.max(0, Number(v || 0))) / maxVal) * plotH;

    series.forEach((ser, si) => {
      const color = CX_COLORS[si % CX_COLORS.length];
      const pts = dates.map((_, i) => `${xAt(i).toFixed(1)},${yAt((ser.values || [])[i] || 0).toFixed(1)}`).join(" ");
      svg.appendChild(svgEl("polyline", {
        points: pts, fill: "none", stroke: color, "stroke-width": "2",
        "stroke-linejoin": "round", "stroke-linecap": "round", "pointer-events": "none",
      }));
    });

    const crosshair = svgEl("line", {
      x1: 0, y1: padT, x2: 0, y2: padT + plotH,
      stroke: "var(--border)", "stroke-width": "1", "stroke-dasharray": "3 3",
      opacity: "0", "pointer-events": "none",
    });
    svg.appendChild(crosshair);

    const slotW = plotW / n;
    dates.forEach((d, i) => {
      const cx = xAt(i);
      const bandX = i === 0 ? padL : cx - slotW / 2;
      const bandW = i === 0 || i === n - 1 ? slotW / 2 : slotW;
      const band = svgEl("rect", { x: bandX, y: padT, width: Math.max(6, bandW), height: plotH, class: "cx-hover-band" });
      band.addEventListener("mousemove", (ev) => {
        crosshair.setAttribute("x1", cx);
        crosshair.setAttribute("x2", cx);
        crosshair.setAttribute("opacity", "1");
        const items = series.map((ser, si) => ({
          label: ser.label, color: CX_COLORS[si % CX_COLORS.length], value: Number((ser.values || [])[i] || 0),
        }));
        showChartTooltip(ttEl, wrapEl, ev.clientX, d, items, "");
      });
      band.addEventListener("mouseleave", () => {
        crosshair.setAttribute("opacity", "0");
        if (ttEl) ttEl.classList.remove("show");
      });
      svg.appendChild(band);
    });

    const tickIndices = n >= 3 ? [0, Math.floor((n - 1) / 2), n - 1] : [0, n - 1];
    tickIndices.forEach((idx, pos) => {
      const anchor = pos === 0 ? "start" : (pos === tickIndices.length - 1 ? "end" : "middle");
      const tx = pos === 0 ? padL : (pos === tickIndices.length - 1 ? W - padR : xAt(idx));
      const txt = svgEl("text", { x: tx, y: H - 6, "text-anchor": anchor, class: "cx-axis-text" });
      txt.textContent = fmtShortDate(dates[idx]);
      svg.appendChild(txt);
    });
  }

  function syncUsageToggleUI() {
    document.querySelectorAll("[data-usage-days]").forEach((b) => {
      b.classList.toggle("active", Number(b.getAttribute("data-usage-days")) === usageDays);
    });
    document.querySelectorAll("[data-win-group]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-win-group") === winGroup);
    });
    document.querySelectorAll("[data-tok-group]").forEach((b) => {
      b.classList.toggle("active", b.getAttribute("data-tok-group") === tokGroup);
    });
  }

  let lastUsageData = null;
  function renderUsageSummary(data) {
    if (!data) return;
    lastUsageData = data;
    syncUsageToggleUI();
    const L = usageLabels();
    const dates = data.dates || [];
    const setEl = (id, text) => { const el = document.getElementById(id); if (el) el.textContent = text; };

    // Section 1: Window Activity (Stacked Bar + 3-Column Vertical-Bar Breakdown)
    const win = data.windows || {};
    const wRange = Number(win.range_total != null ? win.range_total : win.total_launches || 0);
    const wToday = Number(win.today_launches || 0);
    const wLimit = Math.max(1, Number(win.daily_limit || 20000));
    const wRun = Number(win.running_count || 0);

    const upd = fmtUpdatedUtc(data.updated_at || "");
    setEl("usageWinSubtitle", upd ? `${L.winSub} ${L.updatedPrefix} ${upd}` : L.winSub);
    setEl("usageWinTotal", fmtNum(wRange));
    setEl("usageWinToday", `${L.today} ${fmtNum(wToday)} / ${fmtNum(wLimit)}`);
    if (dates.length >= 2) {
      setEl("usageDateRange", `${fmtSlashDate(dates[0])} – ${fmtSlashDate(dates[dates.length - 1])}`);
    }

    const runEl = document.getElementById("usageWinRunning");
    if (runEl) {
      runEl.textContent = "";
      runEl.classList.toggle("live", wRun > 0);
      if (wRun > 0) {
        const dot = document.createElement("span");
        dot.className = "cx-live-dot";
        runEl.appendChild(dot);
      }
      runEl.appendChild(document.createTextNode(`${L.running} ${wRun}`));
    }

    const winSeries = winGroup === "platform" ? (win.daily_by_platform || []) : (win.daily_by_profile || []);
    renderStackedBarChart(
      document.getElementById("usageWinChart"),
      document.getElementById("usageWinTooltip"),
      document.getElementById("usageWinChartWrap"),
      dates,
      winSeries,
      L.launches,
    );

    const bdEl = document.getElementById("usageWinBreakdown");
    if (bdEl) {
      bdEl.textContent = "";
      if (!winSeries.length) {
        const empty = document.createElement("div");
        empty.className = "cx-kpi-meta";
        empty.textContent = L.noData;
        bdEl.appendChild(empty);
      } else {
        const sumAll = Math.max(1, winSeries.reduce((s, it) => s + Number(it.total || 0), 0));
        winSeries.forEach((it, idx) => {
          const pct = (Number(it.total || 0) / sumAll) * 100;
          const pctStr = pct > 0 && pct < 0.1 ? "<0.1%" : `${pct.toFixed(1).replace(/\.0$/, "")}%`;
          const cell = document.createElement("div");
          cell.className = "cx-bd-item";
          const bar = document.createElement("div");
          bar.className = "cx-bd-bar";
          bar.style.background = CX_COLORS[idx % CX_COLORS.length];
          const body = document.createElement("div");
          body.className = "cx-bd-body";
          const nm = document.createElement("div");
          nm.className = "cx-bd-name";
          nm.textContent = it.label;
          nm.title = it.label;
          const val = document.createElement("div");
          val.className = "cx-bd-val";
          val.textContent = pctStr;
          const sub = document.createElement("span");
          sub.className = "cx-bd-sub";
          sub.textContent = `${fmtNum(it.total)} ${L.launches}`;
          val.appendChild(sub);
          body.append(nm, val);
          cell.append(bar, body);
          bdEl.appendChild(cell);
        });
      }
    }

    // Section 2: Models & Tokens (Multi-Series Line Chart + Dot Legend)
    const tok = data.tokens || {};
    const tot = tok.total || { input: 0, output: 0, total: 0, calls: 0 };
    const day = tok.today || { input: 0, output: 0, total: 0, calls: 0 };
    const tRange = Number(tok.range_total != null ? tok.range_total : tot.total || 0);

    setEl("usageTokensTotal", fmtNum(tRange));
    setEl("usageTokensMeta", `${fmtNum(tot.calls)} ${L.calls} · ${L.today} ${fmtNum(day.total)}`);

    const rawModels = tok.daily_by_model || [];
    const ioSeries = (tok.daily_io || [
      { key: "input", label: L.input, total: 0, values: dates.map(() => 0) },
      { key: "output", label: L.output, total: 0, values: dates.map(() => 0) },
    ]).map((s) => ({
      ...s,
      label: s.key === "input" ? L.input : (s.key === "output" ? L.output : s.label),
    }));
    const tokSeries = (tokGroup === "model" && rawModels.length) ? rawModels : ioSeries;

    renderMultiLineChart(
      document.getElementById("usageTokChart"),
      document.getElementById("usageTokTooltip"),
      document.getElementById("usageTokChartWrap"),
      dates,
      tokSeries,
    );

    const legEl = document.getElementById("usageTokLegend");
    if (legEl) {
      legEl.textContent = "";
      tokSeries.forEach((ser, idx) => {
        const item = document.createElement("span");
        item.className = "cx-leg-item";
        const dot = document.createElement("span");
        dot.className = "cx-leg-dot";
        dot.style.background = CX_COLORS[idx % CX_COLORS.length];
        const val = document.createElement("span");
        val.className = "cx-leg-val";
        val.textContent = fmtNum(ser.total || 0);
        item.append(dot, document.createTextNode(ser.label), val);
        legEl.appendChild(item);
      });
    }
  }

  async function loadUsageSummary() {
    const token = window.__MOLTSKIN_API_TOKEN__ || "";
    const btn = document.getElementById("usageRefreshBtn");
    if (btn) btn.classList.add("spinning");
    try {
      const resp = await fetch(`/api/v1/usage/summary?days=${usageDays}`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (!resp.ok) return;
      const body = await resp.json();
      if (body && body.data) renderUsageSummary(body.data);
    } catch (_) {
    } finally {
      if (btn) setTimeout(() => btn.classList.remove("spinning"), 320);
    }
  }

  async function resetUsageTokens() {
    const token = window.__MOLTSKIN_API_TOKEN__ || "";
    try {
      const resp = await fetch("/api/v1/usage/reset-tokens", {
        method: "POST",
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      if (resp.ok) loadUsageSummary();
    } catch (_) {}
  }

  applyAppearance();

  function init() {
    applyAppearance();
    applyAll();
    loadUsageSummary();
    window.addEventListener("hashchange", () => {
      if ((location.hash || "").includes("settings")) loadUsageSummary();
    });
    window.addEventListener("moltskin:langchange", () => {
      if (lastUsageData) renderUsageSummary(lastUsageData);
    });
    document.addEventListener("change", (ev) => {
      const t = ev.target;
      if (t && t.classList && t.classList.contains("ui-lang-select")) {
        setLang(t.value);
      }
    });
    document.addEventListener("click", (ev) => {
      const target = ev.target;
      if (!target || !target.closest) return;
      const modeBtn = target.closest("[data-mode-choice]");
      if (modeBtn) { setMode(modeBtn.getAttribute("data-mode-choice")); return; }
      const accentBtn = target.closest("[data-accent-choice]");
      if (accentBtn) { setAccent(accentBtn.getAttribute("data-accent-choice")); return; }
      const fontBtn = target.closest("[data-font-choice]");
      if (fontBtn) { setFont(fontBtn.getAttribute("data-font-choice")); return; }
      const sizeBtn = target.closest("[data-fontsize-choice]");
      if (sizeBtn) { setFontSize(sizeBtn.getAttribute("data-fontsize-choice")); return; }
      if (target.closest("#usageRefreshBtn")) { loadUsageSummary(); return; }
      if (target.closest("#usageResetTokensBtn")) { resetUsageTokens(); return; }
      const daysBtn = target.closest("[data-usage-days]");
      if (daysBtn) {
        const d = Number(daysBtn.getAttribute("data-usage-days")) === 30 ? 30 : 7;
        if (d !== usageDays) {
          usageDays = d;
          syncUsageToggleUI();
          loadUsageSummary();
        }
        return;
      }
      const winGrpBtn = target.closest("[data-win-group]");
      if (winGrpBtn) {
        winGroup = winGrpBtn.getAttribute("data-win-group") === "platform" ? "platform" : "profile";
        if (lastUsageData) renderUsageSummary(lastUsageData);
        return;
      }
      const tokGrpBtn = target.closest("[data-tok-group]");
      if (tokGrpBtn) {
        tokGroup = tokGrpBtn.getAttribute("data-tok-group") === "io" ? "io" : "model";
        if (lastUsageData) renderUsageSummary(lastUsageData);
        return;
      }
    });

    if (typeof MutationObserver !== "undefined" && document.body) {
      const obs = new MutationObserver((mutations) => {
        if (currentLang === "zh-CN") return;
        for (let i = 0; i < mutations.length; i++) {
          if (mutations[i].addedNodes && mutations[i].addedNodes.length) {
            scheduleApply();
            return;
          }
        }
      });
      obs.observe(document.body, { childList: true, subtree: true });
    }
  }

  window.MoltskinI18n = {
    LANGUAGES: SUPPORTED,
    getLang: () => currentLang,
    setLang,
    t: (text) => translateText(text, currentLang),
    apply: applyAll,
  };
  window.MoltskinAppearance = {
    getMode: () => currentMode,
    setMode,
    getAccent: () => currentAccent,
    setAccent,
    getFont: () => currentFont,
    setFont,
    getFontSize: () => currentFontSize,
    setFontSize,
    refreshUsage: loadUsageSummary,
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
