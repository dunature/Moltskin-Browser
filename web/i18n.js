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
      re: /^(.*?)[\u4e00-\u9fff]+\(([A-Z]{2})\)(.*)$/,
      en: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "en"),
      ja: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "ja"),
      es: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "es"),
      pt: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "pt"),
      fr: (_, pre, cc, post) => translateText(`${pre}${cc}${post}`, "fr"),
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
      re: /^(\d+)\s*秒前$/,
      en: (_, n) => `${n}s ago`,
    },
    {
      re: /^(\d+)\s*分钟前$/,
      en: (_, n) => `${n}m ago`,
    },
    {
      re: /^(\d+)\s*小时前$/,
      en: (_, n) => `${n}h ago`,
    },
    {
      re: /^(\d+)\s*天前$/,
      en: (_, n) => `${n}d ago`,
    },
    {
      re: /^昨天\s+(.+)$/,
      en: (_, t) => `Yesterday ${t}`,
    },
    {
      re: /^([\d,]+)\s*MB\s*物理内存$/,
      en: (_, mb) => `${mb} MB RAM`,
    },
    {
      re: /^([\d,]+)\s*MB\s*进程占用$/,
      en: (_, mb) => `${mb} MB active`,
    },
    {
      re: /^\/\s*(\d+)\s*窗上限$/,
      en: (_, n) => `/ ${n} max`,
    },
    {
      re: /^窗\s*·\s*省约\s*([\d,]+)\s*MB$/,
      en: (_, mb) => `windows · ~${mb} MB saved`,
    },
    {
      re: /^共省约\s*([\d,]+)\s*MB$/,
      en: (_, mb) => `~${mb} MB saved`,
    },
    {
      re: /^并发槽位\s*(\d+)$/,
      en: (_, n) => `${n} slots`,
    },
    {
      re: /^运行\s*·\s*(\d+)\s*待跑(?:排期|任务)$/,
      en: (_, n) => `active · ${n} queued`,
    },
    {
      re: /^自动腾挪\s*(\d+)\s*次$/,
      en: (_, n) => `${n} auto-swaps`,
    },
    {
      re: /^闲置\s+(.+)$/,
      en: (_, t) => `Idle ${t}`,
    },
    {
      re: /^(\d+)\s*个标签页(.*)$/,
      en: (_, n, rest) => `${n} tabs${rest}`,
    },
    {
      re: /^共\s*(\d+)\s*个(?:任务|采集任务|采集队列)$/,
      en: (_, n) => `${n} jobs`,
    },
    {
      re: /^共\s*(\d+)\s*家店铺$/,
      en: (_, n) => `${n} stores`,
    },
    {
      re: /^共\s*(\d+)\s*个分组$/,
      en: (_, n) => `${n} groups`,
    },
    {
      re: /^共\s*(\d+)\s*个纳管环境$/,
      en: (_, n) => `${n} profiles`,
    },
    {
      re: /^共\s*(\d+)\s*条线索$/,
      en: (_, n) => `${n} leads`,
    },
    {
      re: /^共\s*(\d+)\s*条结果$/,
      en: (_, n) => `${n} results`,
    },
    {
      re: /^共\s*(\d+)\s*段对话$/,
      en: (_, n) => `${n} chats`,
    },
    {
      re: /^共\s*(\d+)\s*条计划（启用\s*(\d+)\s*条）$/,
      en: (_, total, act) => `${total} schedules (${act} active)`,
    },
    {
      re: /^(\d+)\s*个可用（已打开\s*(\d+)\s*个）$/,
      en: (_, total, op) => `${total} available (${op} open)`,
    },
    {
      re: /^已打开窗口\s*\((\d+)\)$/,
      en: (_, n) => `Open Windows (${n})`,
    },
    {
      re: /^(\d+)\s*条结果\s*·\s*(\d+)\s*个邮箱$/,
      en: (_, r, e) => `${r} results · ${e} emails`,
    },
    {
      re: /^(\d+)\s*个采集任务$/,
      en: (_, n) => `${n} scrape jobs`,
    },
    {
      re: /^(\d+)\s*家(?:在营)?店铺$/,
      en: (_, n) => `${n} stores`,
    },
    {
      re: /^运行中\s*(\d+)$/,
      en: (_, n) => `${n} running`,
    },
    {
      re: /^净变化\s*([+\-\d.,KMB]+)$/,
      en: (_, d) => `Net ${d}`,
    },
    {
      re: /^(\d+)\s*核$/,
      en: (_, n) => `${n} cores`,
    },
    {
      re: /^打开\s*(\d+)\s*次$/,
      en: (_, n) => `Opened ${n}×`,
    },
    {
      re: /^每\s*(\d+)\s*分钟$/,
      en: (_, n) => `Every ${n}m`,
    },
    {
      re: /^(\d{4})\s*年\s*(\d{1,2})\s*月$/,
      en: (_, y, m) => `${y}-${String(m).padStart(2, "0")}`,
    },
    {
      re: /^检测时间\s+(.+)$/,
      en: (_, t) => `Checked ${translateText(t, "en")}`,
    },
    {
      re: /^([A-Z]{2})\s*站$/,
      en: (_, r) => `${r} Store`,
    },
    {
      re: /^快速新建：(.+)$/,
      en: (_, rest) => `Quick create: ${translateText(rest, "en")}`,
    },
    {
      re: /^一键新建\s+(.+?)\s+防封窗口$/,
      en: (_, p) => `Quick-create ${p} hardened window`,
    },
    {
      re: /^一键新建\s+(.+?)\s+店铺窗口.*$/,
      en: (_, p) => `Quick-create ${p} isolated store window`,
    },
    {
      re: /^点击更换代理：(.+)$/,
      en: (_, rest) => `Change proxy: ${translateText(rest, "en")}`,
    },
    {
      re: /^选择\s+(.+)$/,
      en: (_, rest) => `Select ${translateText(rest, "en")}`,
    },
    {
      re: /^(.+)\s*·\s*Moltskin$/,
      en: (_, left) => `${translateText(left.trim(), "en")} · Moltskin`,
      ja: (_, left) => `${translateText(left.trim(), "ja")} · Moltskin`,
      es: (_, left) => `${translateText(left.trim(), "es")} · Moltskin`,
      pt: (_, left) => `${translateText(left.trim(), "pt")} · Moltskin`,
      fr: (_, left) => `${translateText(left.trim(), "fr")} · Moltskin`,
    },
    {
      re: /^覆盖\s*([\d,]+)\s*\/\s*([\d,]+)\s*窗$/,
      en: (_, a, b) => `Covers ${a} / ${b} windows`,
    },
    {
      re: /^([\d,]+)\s*\/\s*([\d,]+)\s*家已绑代理\s*IP$/,
      en: (_, a, b) => `${a} / ${b} proxy IP bound`,
    },
    {
      re: /^([\d,]+)\s*\/\s*([\d,]+)\s*家开启安全起始页$/,
      en: (_, a, b) => `${a} / ${b} safe start page on`,
    },
    {
      re: /^([\d,]+)\s*家\s*2FA\s*·\s*([\d,]+)\s*条\s*Cookie$/,
      en: (_, a, b) => `${a} 2FA · ${b} Cookies`,
    },
    {
      re: /^余量\s*([\d,]+)$/,
      en: (_, n) => `${n} remaining`,
    },
    {
      re: /^(\d+)%\s*负载$/,
      en: (_, n) => `${n}% load`,
    },
    {
      re: /^\/\s*([\d,]+)\s*可用$/,
      en: (_, n) => `/ ${n} available`,
    },
    {
      re: /^\/\s*([\d,]+)\s*已启用$/,
      en: (_, n) => `/ ${n} enabled`,
    },
    {
      re: /^系统网络（当前出口：(.+)）$/,
      en: (_, rest) => `System Net (Current exit: ${translateText(rest, "en")})`,
    },
    {
      re: /^系统网络\s*·\s*(.+)$/,
      en: (_, rest) => `System Net · ${translateText(rest, "en")}`,
    },
  ];

  const EN_FULL = {
    "! 固定 IP 锁": "! Static IP Lock",
    "\");\n      } else {\n        hasWarn = true;\n        setGateItem(\"gcTagIp\", \"gcSubIp\", \"warn\", \"未锁固定 IP\",": "\");\n      } else {\n        hasWarn = true;\n        setGateItem(\"gcTagIp\", \"gcSubIp\", \"warn\", \"No Static IP Bound\",",
    "\");\n      } else {\n        setGateItem(\"gcTagEnv\", \"gcSubEnv\", \"pass\", \"防泄露对齐\",": "\");\n      } else {\n        setGateItem(\"gcTagEnv\", \"gcSubEnv\", \"pass\", \"Leak Protection Aligned\",",
    "\");\n      } else {\n        setGateItem(\"gcTagGeo\", \"gcSubGeo\", \"pass\", \"地区一致\",": "\");\n      } else {\n        setGateItem(\"gcTagGeo\", \"gcSubGeo\", \"pass\", \"Region Matched\",",
    "\";\n        show(\"storeGateHint\", \"代理已连通，请留意上方黄色提示项后再进入卖家后台。\");\n      } else {\n        pill.className = \"gate-pill pass\";\n        pill.textContent = \"✅ 代理 IP 与网络检测全部正常\";\n        btn.className = \"gate-enter-btn\";\n        btn.textContent =": "\";\n        show(\"storeGateHint\", \"Proxy connected; please review the yellow warning items above before entering Seller Central.\");\n      } else {\n        pill.className = \"gate-pill pass\";\n        pill.textContent = \"✅ Proxy IP & Network Checks All Passed\";\n        btn.className = \"gate-enter-btn\";\n        btn.textContent =",
    "\";\n        } else {\n          fieldStatus = \"指定文本均已定位\";\n          locatedCount++;\n        }\n      }\n      return": "\";\n        } else {\n          fieldStatus = \"All specified text located\";\n          locatedCount++;\n        }\n      }\n      return",
    "\";\n    el.innerHTML = agentCardHead(\"多窗口页面快照\", counts) +": "\";\n    el.innerHTML = agentCardHead(\"Multi-Window Page Snapshots\", counts) +",
    "# 网页采集结果导出": "# Web Scraping Results Export",
    "## 各浏览器窗口独立记忆上下文（严格按窗口隔离，请勿跨窗口混用人设）": "## Per-Profile Isolated Memory Context (Strictly isolated per profile; do not mix personas across profiles)",
    "## 当前用户在输入框显式绑定（@Pin）的目标窗口": "## Target Profiles Explicitly Pinned (@Pin) by User in Input",
    "### [窗口 #": "### [Profile #",
    "### 正文内容": "### Body Content",
    "#1 TikTok · 短视频主号": "#1 TikTok · Main Short-Video",
    "#10 Telegram · 频道运营号": "#10 Telegram · Channel Ops",
    "#12 Demo US Shop（当前 0 条 Cookie）": "#12 Demo US Shop (0 Cookies)",
    "#2 X · 推文运营号": "#2 X · Post Ops",
    "#3 Instagram · 视觉种草号": "#3 Instagram · Visual Growth",
    "#4 YouTube · 频道主号": "#4 YouTube · Main Channel",
    "#5 Facebook · 公共主页号": "#5 Facebook · Public Page",
    "#6 LinkedIn · B2B 品牌号": "#6 LinkedIn · B2B Brand",
    "#7 Reddit · 社区口碑号": "#7 Reddit · Community Buzz",
    "#8 Pinterest · 灵感图钉号": "#8 Pinterest · Inspiration Pins",
    "#9 Discord · 社群管理号": "#9 Discord · Community Mod",
    "${esc(label)} 草稿": "${esc(label)} Draft",
    "${esc(p.account_username)}（点击管理账密）": "${esc(p.account_username)} (Manage credentials)",
    "${thread.pinned ? '取消置顶' : '置顶对话'}": "${thread.pinned ? 'Unpin thread' : 'Pin thread'}",
    "'（支持 mp4/mov/webm/jpg/png/webp/gif）": "' (supports mp4/mov/webm/jpg/png/webp/gif)",
    "(?:Orders\\s+today|今日订单|待发货订单)\\s*[:：]?\\s*(\\d{1,6})": "(?:Orders\\s+today|Today's\\s+orders|Pending\\s+orders)\\s*[:]?\\s*(\\d{1,6})",
    "(?:Sales\\s+today|Today's\\s+sales|今日销售额|GMV)\\s*[:：]?\\s*(?:US\\$|\\$|€|£|¥)?\\s*(\\d[\\d,]*(?:\\.\\d{1,2})?)": "(?:Sales\\s+today|Today's\\s+sales|Daily\\s+sales|GMV)\\s*[:]?\\s*(?:US\\$|\\$|€|£|¥)?\\s*(\\d[\\d,]*(?:\\.\\d{1,2})?)",
    "(?:Unshipped|即将逾期|待发货)\\s*[:：]?\\s*(\\d{1,5})": "(?:Unshipped|Due\\s+soon|Awaiting\\s+shipment)\\s*[:]?\\s*(\\d{1,5})",
    "(\\d+(?:[.,]\\d+)?\\s*[KMBW万]?)\\s*(?:Followers|Subscribers|粉丝|关注者)": "(\\d+(?:[.,]\\d+)?\\s*[KMBW]?)\\s*(?:Followers|Subscribers|Fans)",
    "(\\d+(?:[.,]\\d+)?\\s*[KMBW万]?)\\s*(?:Following|正在关注)": "(\\d+(?:[.,]\\d+)?\\s*[KMBW]?)\\s*(?:Following)",
    "(\\d+(?:[.,]\\d+)?\\s*[KMBW万]?)\\s*(?:Likes|获赞|赞)": "(\\d+(?:[.,]\\d+)?\\s*[KMBW]?)\\s*(?:Likes|Upvotes)",
    "(\\d+(?:[.,]\\d+)?\\s*[KMBW万]?)\\s*(?:Views|Impressions|播放|浏览)": "(\\d+(?:[.,]\\d+)?\\s*[KMBW]?)\\s*(?:Views|Impressions|Plays)",
    "(\\d+(?:[.,]\\d+)?\\s*[KMBW万]?)\\s*(?:views|upvotes|likes|播放|赞)": "(\\d+(?:[.,]\\d+)?\\s*[KMBW]?)\\s*(?:views|upvotes|likes|plays)",
    "(\\d[\\d,.]*\\s*[KMBW万]?)\\s*(?:ratings|reviews|条评价|条评论|comments)": "(\\d[\\d,.]*\\s*[KMBW]?)\\s*(?:ratings|reviews|comments)",
    "(post|tweet|publish|submit|reply|send|share|confirm|delete|remove|发布|发帖|推文|发送|提交|确认发布|删除)": "(post|tweet|publish|submit|reply|send|share|confirm|delete|remove)",
    ") 不一致": ") mismatch",
    ") 不一致，已阻止打开以防异地跳 IP 触发平台验证": ") mismatch; launch blocked to prevent IP jump verification",
    ") 不一致，已阻止跳 IP 启动": ") mismatch; blocked launch due to IP jump",
    ") 不一致，请确认是否为跨区运营": ") mismatch; please confirm if this is cross-region operation",
    ") 与代理国家 (": ") and proxy country (",
    ") 与店铺锁定的固定 IP (": ") and store's locked static IP (",
    ") 与登记站点 (": ") and registered site (",
    ") 与锁定固定 IP (": ") and locked static IP (",
    ")})，高风控平台建议使用静态住宅宽带": ")}), static residential ISP recommended for high-risk platforms",
    ")}，点击解除": ")}, click to unlock",
    ")，已暂停该窗口避免触发风控": "); profile paused to avoid risk triggers",
    ")，当前代理尚未测速确认出口 IP": "); current proxy has not been tested to confirm exit IP",
    ")，访问": "), visiting",
    "+ 接入 / 切换其他模型 API…": "+ Connect / Switch Model API…",
    "+ 插入 {1..5} 自动翻页": "+ Insert {1..5} auto-pagination",
    "+ 输入自定义字段名（如 微信号 / 销量）按回车": "+ Add custom field (e.g., WeChat / Sales) and press Enter",
    "- **所属任务**：": "- **Task**: ",
    "- **来源链接**：": "- **Source URL**: ",
    "- 上次停留页面：": "- Last Visited Page: ",
    "- 序号 #": "- No. #",
    "- 最近操作轨迹：": "- Recent Activity: ",
    "- 标准操作流程 (SOP)：": "- Standard Operating Procedure (SOP): ",
    "- 独立记忆规则：": "- Isolated Memory Rules: ",
    "- 账号人设/语气：": "- Account Persona / Tone: ",
    "/ 0 已启用": "/ 0 enabled",
    "/ 10 窗上限": "/ 10 max",
    "/ 代理": "/ Proxy",
    "/ 实测": "/ Measured",
    "0 MB 物理内存": "0 MB RAM",
    "0 MB 进程占用": "0 MB process",
    "0 家 2FA · 0 条 Cookie": "0 2FA · 0 Cookies",
    "0 次": "0 times",
    "0 次调用 · 今日 0": "0 calls · 0 today",
    "0% · 已存 0 条": "0% · 0 saved",
    "1 / 1 家已绑代理 IP": "1 / 1 proxy IP bound",
    "1 / 1 家开启安全起始页": "1 / 1 safe start page on",
    "1 节点": "1 node",
    "1. 使用非店铺独立买家窗口截图对方 Seller Profile、Business Address 与跟卖报价": "1. Use an independent non-store buyer profile to screenshot the hijacker's Seller Profile, Business Address, and offer listing",
    "100 条/页": "100 / page",
    "14 天周期 · 每次 10 分钟": "14-day cycle · 10 min/session",
    "14 天周期 · 每次 15 分钟": "14-day cycle · 15 min/session",
    "1688/工厂拿货价 (¥ RMB)": "1688 / Factory Cost (¥ RMB)",
    "17TRACK 国际物流查询": "17TRACK Global Tracking",
    "1–3★ 买家中差评": "1–3★ Negative Reviews",
    "2. 先通过买家号发送本封站内 Cease & Desist 警告信（严禁包含威胁或辱骂字眼，保持客观法务措辞）": "2. Send this in-platform Cease & Desist notice via the buyer account first (strictly no threats or abusive language; keep an objective legal tone)",
    "20 条/页": "20 / page",
    "2026 年 12 月": "December 2026",
    "24h 必回买家站内信 (SLA)": "24h Buyer Message SLA",
    "24h 必回买家站内信 SLA、零违规词差评合规安抚草稿与 TikTok Shop 达人寄样挂车追踪": "24h buyer message SLA, policy-safe review appeal drafts, and TikTok Shop creator sample & cart tracking",
    "2FA TOTP 密钥（可选）": "2FA TOTP Secret (optional)",
    "2FA 与老店免登录": "2FA & Cookie Auto-Login",
    "2FA 密钥不能为空": "2FA secret cannot be empty",
    "2FA 密钥必须是有效的 Base32 字符（A-Z、2-7）或 otpauth:// 链接": "2FA secret must be valid Base32 characters (A-Z, 2-7) or an otpauth:// URI",
    "3. 若 24 小时未下架，用买家号执行 Test Buy 下单留存 Order ID，收货拍摄包装/钢印/UPC 差异对比照并提交 Brand Registry": "3. If not removed within 24 hours, place a Test Buy via the buyer account, save the Order ID, photograph packaging/stamping/UPC differences upon delivery, and submit to Brand Registry",
    "4 个窗口轮流抓 · 每 5 页换号": "Rotate 4 profiles · switch every 5 pages",
    "4:5 多图轮播 Carousel": "4:5 Multi-Image Carousel",
    "4K 桌面硬件与生产力工具深度评测频道 (@PixelForgeLab)。标题强调实测帧率与长测结论，描述结构清晰（章节时间戳 + 核心配置清单）。": "4K desktop hardware and productivity gear in-depth review channel (@PixelForgeLab). Titles highlight measured FPS and long-term verdicts, with structured descriptions (chapter timestamps + core specs list).",
    "50 条/页": "50 / page",
    "7 天周期 · 每次 10 分钟": "7-day cycle · 10 min/session",
    "7 天周期 · 每次 12 分钟": "7-day cycle · 12 min/session",
    ": \"\"}。升级仅替换客户端程序，全部浏览器窗口、Cookie 登录态与本地配置 100% 保留。": ": \"\"}. The update only replaces the client app; all browser profiles, cookie sessions, and local settings are 100% preserved.",
    ": \"亏损不可投\";\n    $(\"pfCostBreakdown\").textContent =": ": \"Unprofitable (Do Not Run)\";\n    $(\"pfCostBreakdown\").textContent =",
    ": \"全部店铺已绑定独立固定 IP\");\n    strip.innerHTML =": ": \"All stores bound to dedicated static IPs\");\n    strip.innerHTML =",
    ": \"待输入文案\";\n    return": ": \"Pending copy\";\n    return",
    "> 来源：": "> Source: ",
    "AI 中控侧栏": "AI Control Sidebar",
    "AI 中控模型与 API 接口": "AI Model & API Settings",
    "AI 多窗口中控与群控同步": "AI Multi-Profile Control & Sync",
    "AI 对话指令": "AI Prompt",
    "AI 工具与跨境效率日报频道 (@nova_alpha)。每日精选 3 条高价值动态，采用紧凑要点排版。": "AI tools & cross-border productivity daily channel (@nova_alpha). 3 curated high-value updates daily in a compact bullet layout.",
    "AI 执行失败": "AI execution failed",
    "AI 按要求自由提取": "AI Custom Extract",
    "AI 按要求自由提取（任意网站）": "AI Custom Extraction (Any Website)",
    "AI 操控中": "AI Controlling",
    "AI 智能体": "AI Agent",
    "AI 智能体任务未填写指令内容": "AI Agent task instruction is empty",
    "AI 智能体定时巡检": "Scheduled AI Patrol",
    "AI 智能体已完成定时指令": "AI Agent completed scheduled instruction",
    "AI 智能体执行指令（支持任意自然语言网页任务）": "AI Agent Prompt (any natural-language web task)",
    "AI 智能体自然语言指令": "AI Agent Prompt",
    "AI 窗口": "AI Profiles",
    "AI 窗口环境检测": "AI Profile Environment Check",
    "AI 网页": "AI Web",
    "AI 自定义提取任务": "AI Custom Extraction",
    "AI 自由提取网页": "AI Freeform Web Extract",
    "AI 防封保护拦截：当前代理出口 IP (": "AI Anti-Ban Guard blocked: Current proxy exit IP (",
    "AI 防封保护拦截：该窗口已开启「固定 IP 保护」，当前未绑定代理，已阻止本机直连启动以防秒封": "AI Anti-Ban Guard blocked: \"Static IP Guard\" is enabled for this profile, but no proxy is bound. Direct local launch blocked to prevent instant ban",
    "AI 防封稳定窗口列表": "AI Anti-Ban Profiles",
    "AI托管": "AI Managed",
    "API Key 后才能拉取模型列表": "API Key before fetching the model list",
    "API Key，请点击右上角接口设置图标或前往「设置」填写。": "API Key. Click the API settings icon in the top-right or go to Settings to enter it.",
    "API 错误 (HTTP": "API Error (HTTP",
    "ASIN / SKU · 商品标题": "ASIN / SKU · Product Title",
    "ASIN / SKU 编号": "ASIN / SKU",
    "AU · 澳洲站": "AU · Australia",
    "Affiliate 达人广场": "Affiliate Creator Hub",
    "Amazon Ads 广告中心": "Amazon Ads Console",
    "Amazon FBA / TikTok Shop / 独立站 / Temu 全成本毛利、保本底价与保本广告 ROAS 实时推演": "Real-time landed margin, break-even price, and break-even ROAS for Amazon FBA, TikTok Shop, DTC, and Temu",
    "Amazon FBA 北美/欧洲站": "Amazon FBA NA / EU",
    "Amazon US 北美站": "Amazon US",
    "Amazon · US 店": "Amazon · US Store",
    "Amazon · US站": "Amazon · US",
    "Amazon · US站 · New York · 打开先测IP": "Amazon · US · New York · Check IP on launch",
    "Amazon 北美旗舰店": "Amazon NA Flagship",
    "Amazon 卖家后台": "Amazon Seller Central",
    "Amazon 商品搜索": "Amazon Product Search",
    "Amazon 抓价格差评": "Amazon Price & Review Scraper",
    "Amazon 搜索商品": "Search Amazon Products",
    "BSR 排名 · 评分": "BSR · Rating",
    "BSR 排名 如 420": "BSR, e.g. 420",
    "Base32 密钥（可选）": "Base32 Secret (optional)",
    "Base32 密钥（编辑时留空保持不变）": "Base32 Secret (leave blank to keep current)",
    "Bing 搜索": "Bing Search",
    "Brand Registry 品牌备案": "Amazon Brand Registry",
    "BrowserScan 检测": "BrowserScan Check",
    "CA · 加拿大站": "CA · Canada",
    "CONNECT 缺少目标主机": "CONNECT missing target host",
    "CPU / 内存": "CPU / RAM",
    "CPU 架构": "CPU Architecture",
    "CPU 核数": "CPU Cores",
    "CRX 头部 protobuf 字段异常": "Invalid protobuf field in CRX header",
    "CRX 头部不完整": "Incomplete CRX header",
    "CRX 头部长度越界": "CRX header length out of bounds",
    "CRX 扩展文件损坏（头部过短）": "Corrupted CRX extension file (header too short)",
    "CRX2 扩展头部长度越界": "CRX2 extension header length out of bounds",
    "CRX2 扩展文件损坏": "Corrupted CRX2 extension file",
    "CRX3 扩展头部长度越界": "CRX3 extension header length out of bounds",
    "CSS 选择器（留空输至当前焦点）": "CSS selector (leave blank for active focus)",
    "CSV 引号格式错误": "Malformed CSV quotes",
    "Canvas 噪声种子无效": "Invalid Canvas noise seed",
    "Canvas 读取受限": "Canvas readback restricted",
    "Chromium · 像素噪声 · 音频噪声 · 字体站点授权": "Chromium · Pixel Noise · Audio Noise · Font Permissions",
    "Chromium 代理协议须为 HTTP、HTTPS 或 SOCKS5": "Chromium proxy protocol must be HTTP, HTTPS, or SOCKS5",
    "Chromium 使用本机操作系统": "Chromium uses host OS",
    "Chromium 默认打开空白页。": "Chromium opens a blank page by default.",
    "Claude / ChatGPT / Gemini 防封防降智稳定环境": "Stable anti-ban, anti-throttle profiles for Claude, ChatGPT & Gemini",
    "Cookie JSON 格式无效": "Invalid Cookie JSON format",
    "Cookie Robot 自动养号预热": "Cookie Robot Auto Warm-up",
    "Cookie SameSite 字段无效": "Invalid Cookie SameSite attribute",
    "Cookie 到期时间格式无效": "Invalid Cookie expiration format",
    "Cookie 到期时间超出范围": "Cookie expiration out of range",
    "Cookie 名称格式无效": "Invalid Cookie name format",
    "Cookie 域名格式无效": "Invalid Cookie domain format",
    "Cookie 字段包含无效字符": "Cookie field contains invalid characters",
    "Cookie 字段名称重复": "Duplicate Cookie field name",
    "Cookie 布尔字段格式无效": "Invalid Cookie boolean field format",
    "Cookie 缺少有效的值": "Cookie missing a valid value",
    "Cookie 缺少有效的名称或域名": "Cookie missing a valid name or domain",
    "Cookie 路径格式无效": "Invalid Cookie path format",
    "Cookie 预热": "Cookie Warm-up",
    "Cookie 预热养号": "Cookie Warm-up",
    "Cookie 预热站点轨迹": "Cookie Warm-up Sites",
    "CreepJS 指纹": "CreepJS Fingerprint",
    "CreepJS 自检截图": "CreepJS Check Screenshot",
    "DE · 德国/欧洲站": "DE · Germany / EU",
    "Day 10–14 投产期：解锁行业图文发布与客户建联": "Days 10–14 Scale-Up: Unlock industry posts & client outreach",
    "Day 11–14 成熟期：信誉分达标，可正常发布讨论主帖": "Days 11–14 Mature: Karma threshold met; normal main posts unlocked",
    "Day 1–3 冷启动：搜索赛道词刷 For You 完播停留，暂不发帖": "Days 1–3 Cold Start: Search niche keywords & watch For You to completion; no posting",
    "Day 1–3 浏览期：刷 Explore 与同调性账号收藏帖子，暂不发帖": "Days 1–3 Browse: Scroll Explore & save posts from similar accounts; no posting",
    "Day 1–3 观影期：搜索行业词自然观看长视频与 Shorts，暂不上传": "Days 1–3 Watch: Search niche terms & watch long videos and Shorts organically; no uploads",
    "Day 1–3 静默期：阅读同领域推文串并收藏书签，暂不发推": "Days 1–3 Silent: Read niche threads & bookmark tweets; no tweeting",
    "Day 1–4 潜水期：浏览垂直版块长帖并随机 Upvote，禁发主帖": "Days 1–4 Lurking: Browse niche subreddits & randomly upvote; no main posts",
    "Day 1–4 静置期：完善职业资料，每日阅读行业动态流": "Days 1–4 Resting: Complete career profile & read daily industry feed",
    "Day 4–5 互动期：在头部推文下补充高质量回复积累权重": "Days 4–5 Engage: Leave thoughtful replies on top tweets to build authority",
    "Day 4–5 互动期：完整观看 Story 并随机点赞同垂类 Reels": "Days 4–5 Engage: Watch full Stories & randomly like niche Reels",
    "Day 4–5 订阅期：订阅同赛道频道并随机点赞优质内容": "Days 4–5 Subscribe: Subscribe to niche channels & randomly like quality videos",
    "Day 4–5 轻互动：随机点赞收藏同垂类视频，自动解锁发帖": "Days 4–5 Light Engage: Randomly like & save niche videos; auto-unlock posting",
    "Day 5–10 评论期：在热帖下自然回复积累 Comment Karma": "Days 5–10 Commenting: Reply naturally on hot posts to build Comment Karma",
    "Day 5–9 互动期：给同行动态点赞评论，少量发送连接请求": "Days 5–9 Engage: Like & comment on peer posts; send a few connection requests",
    "Day 6–7 发布期：开启日常原创推文发布": "Days 6–7 Publish: Start posting regular original tweets",
    "Day 6–7 首发期：解锁图文轮播与 Reels 正常发布": "Days 6–7 Launch: Unlock normal carousel & Reels posting",
    "Day 6–7 首投期：正常发布原创视频，观察基础播放池": "Days 6–7 First Posts: Publish original videos & monitor baseline traffic pool",
    "Day 6–7 首投期：解锁 Shorts 与长视频日常排期上传": "Days 6–7 First Uploads: Unlock scheduled Shorts & long-form video uploads",
    "DeepSeek · 未配置": "DeepSeek · Not configured",
    "Discord · 未填账号（点击管理该平台账密）": "Discord · No account (manage credentials)",
    "Discord 开发者社群": "Discord Developer Community",
    "Etsy Ads 站内推广": "Etsy Ads",
    "FBA/FBT 尾程派送费 ($)": "FBA/FBT Fulfillment Fee ($)",
    "Facebook · 未填账号（点击管理该平台账密）": "Facebook · No account (manage credentials)",
    "GitHub 搜索": "GitHub Search",
    "GitHub 搜索开源项目": "Search GitHub Repos",
    "Google 全网搜索": "Google Web Search",
    "Google 关键词搜索获客": "Google Keyword Lead Search",
    "Google 搜索": "Google Search",
    "HTTP 代理": "HTTP Proxy",
    "HTTP 代理用户名不能包含冒号": "HTTP proxy username cannot contain a colon",
    "HTTP 头部超过大小限制": "HTTP header exceeds size limit",
    "HTTP 请求缺少目标主机": "HTTP request missing target host",
    "HTTP/HTTPS 代理用户名不能包含冒号": "HTTP/HTTPS proxy username cannot contain a colon",
    "HTTPS 代理": "HTTPS Proxy",
    "IP 冲突 / 变动": "IP Conflict / Change",
    "IP 变动已拦": "IP Change Blocked",
    "IP 或域名": "IP or hostname",
    "IP 所在地区": "IP Region",
    "IP 所在时区": "IP Timezone",
    "IP 来源 · IPinfo，暂无地理信息": "IP source · IPinfo, no geo data",
    "IP 来源 · ipify / 地理信息 · 本地 IP 库": "IP source · ipify / Geo · Local IP DB",
    "IP 来源 · ipify，暂无地理信息": "IP source · ipify, no geo data",
    "IP 来源 · ipify，正在查询本地 IP 库…": "IP source · ipify, looking up local IP DB…",
    "IP 漂移已锁": "IP Drift Locked",
    "IP 漂移阻断": "IP Drift Block",
    "IPinfo 出口检测": "IPinfo Exit Check",
    "IPinfo 归属地": "IPinfo Location",
    "IPv4 候选可显示配置的出口地址。IPv6 出口只使用实际分配的 TURN 中继，网站需要提供可用的 TURN 服务。": "IPv4 candidates may expose the configured exit address. IPv6 exits only use assigned TURN relays and require a valid TURN server.",
    "IPv4 出口，可向网站报告配置地址": "IPv4 exit, reports configured address",
    "IPv4 地址无效": "Invalid IPv4 address",
    "IPv6 出口需要网站提供可用的 TURN 中继。": "IPv6 exits require a valid TURN relay.",
    "IPv6 出口，仅使用真实 TURN 中继": "IPv6 exit, real TURN relay only",
    "IPv6 地址无效": "Invalid IPv6 address",
    "Instagram · 未填账号（点击管理该平台账密）": "Instagram · No account (manage credentials)",
    "Instagram 视觉号预热": "Instagram Account Warm-up",
    "Instagram 视觉号预热（7 天）": "Instagram Account Warm-up (7d)",
    "Instagram 视觉穿搭号": "Instagram Fashion & Visuals",
    "JP · 日本站": "JP · Japan",
    "JS 执行异常": "JS execution error",
    "JS 表达式不能为空": "JS expression cannot be empty",
    "LinkedIn B2B 账号预热": "LinkedIn B2B Warm-up",
    "LinkedIn B2B 账号预热（14 天）": "LinkedIn B2B Warm-up (14d)",
    "LinkedIn · 未填账号（点击管理该平台账密）": "LinkedIn · No account (manage credentials)",
    "Linux Workstation (8/12核 / 8GB)": "Linux Workstation (8/12-Core / 8GB)",
    "Linux 桌面（跨系统兼容模拟）": "Linux Desktop (cross-OS emulation)",
    "MX · 墨西哥站": "MX · Mexico",
    "MY · 马来站": "MY · Malaysia",
    "MacBook Air / Pro (Apple M3 · 8核 / 8-16GB)": "MacBook Air / Pro (Apple M3 · 8-Core / 8-16GB)",
    "MacBook Air 13\" (Apple M1 · 8核 / 8GB)": "MacBook Air 13\" (Apple M1 · 8-Core / 8GB)",
    "MacBook Air 13.6\" (Apple M2 · 8核 / 8-16GB)": "MacBook Air 13.6\" (Apple M2 · 8-Core / 8-16GB)",
    "MacBook Pro / Mac mini (Apple M4 · 10核 / 16GB+)": "MacBook Pro / Mac mini (Apple M4 · 10-Core / 16GB+)",
    "MacBook Pro 14\"/16\" (Apple M1 Pro · 8/10核 / 16GB+)": "MacBook Pro 14\"/16\" (Apple M1 Pro · 8/10-Core / 16GB+)",
    "MacBook Pro 14\"/16\" (Apple M2 Pro · 10/12核 / 16GB+)": "MacBook Pro 14\"/16\" (Apple M2 Pro · 10/12-Core / 16GB+)",
    "MacBook Pro 14\"/16\" (Apple M3 Pro · 11/12核 / 18GB+)": "MacBook Pro 14\"/16\" (Apple M3 Pro · 11/12-Core / 18GB+)",
    "Markdown 全文": "Full Markdown",
    "Meta Ads 广告管理": "Meta Ads Manager",
    "Moltskin Browser · 开店前代理 IP 安全起始页": "Moltskin Browser · Pre-Store Proxy Security Start Page",
    "Moltskin Chromium 请使用原生指纹字段而非旧版 fingerprint 对象": "Moltskin Chromium requires native fingerprint fields instead of the legacy fingerprint object",
    "Moltskin Chromium 默认版本": "Moltskin Chromium Default",
    "Netscape 格式无法保存 Cookie 的分区或容器信息，请导出 JSON。": "Netscape format cannot store Cookie partition or container info; please export as JSON.",
    "Pinterest · 未填账号（点击管理该平台账密）": "Pinterest · No account (manage credentials)",
    "PixelScan 检测": "PixelScan Check",
    "Reddit · 未填账号（点击管理该平台账密）": "Reddit · No account (manage credentials)",
    "Reddit 搜索": "Reddit Search",
    "Reddit 搜索社区帖子": "Search Reddit Posts",
    "Reddit 极客社区号": "Reddit Tech Community",
    "Reddit 社区攒 Karma": "Reddit Karma Warm-up",
    "Reddit 社区攒 Karma（14 天）": "Reddit Karma Warm-up (14d)",
    "SG · 新加坡站": "SG · Singapore",
    "SOCKS5 主机名过长": "SOCKS5 hostname is too long",
    "SOCKS5 代理": "SOCKS5 Proxy",
    "SOCKS5 代理不支持所选认证方式": "SOCKS5 proxy does not support the selected authentication method",
    "SOCKS5 凭据过长": "SOCKS5 credentials are too long",
    "SOCKS5 地址类型未知": "Unknown SOCKS5 address type",
    "SOCKS5 握手失败": "SOCKS5 handshake failed",
    "SOCKS5 认证失败": "SOCKS5 authentication failed",
    "SOCKS5 连接目标失败": "SOCKS5 failed to connect to target",
    "SOCKS5 隧道建立失败：": "Failed to establish SOCKS5 tunnel: ",
    "Seller Central 卖家后台": "Seller Central",
    "Shopee 东南亚本土/跨境店": "Shopee SEA Local / Cross-Border Store",
    "Shopee 中国卖家中心": "Shopee China Seller Center",
    "Shopee 站点卖家后台": "Shopee Seller Center",
    "Shopify 品牌独立站 (DTC)": "Shopify DTC Brand Store",
    "Shopify 店铺管理后台": "Shopify Store Admin",
    "Shopify 独立站": "Shopify Store",
    "Solo 全权": "Solo Autonomous",
    "Solo 全自主并发执行，全程无需人工介入": "Solo runs autonomously in parallel with zero manual intervention",
    "Solo 高敏发布 / 提交全权": "Solo Auto-Approve Publish / Submit",
    "Solo模式 · 全程自主并发免确认": "Solo Mode · Autonomous parallel execution",
    "Solo模式：全程自主并发操控，实时画面同步回传，可随时中断。": "Solo Mode: Autonomous parallel execution with live screen streaming; stop anytime.",
    "TOTP 位数无效": "Invalid TOTP digits",
    "TOTP 刷新周期须在 10–120 秒之间": "TOTP refresh period must be between 10 and 120 seconds",
    "TOTP 周期无效": "Invalid TOTP period",
    "TOTP 验证码位数仅支持 6 位或 8 位": "TOTP code must be 6 or 8 digits",
    "TXT / CSV · UTF-8 · 最大 2 MiB": "TXT / CSV · UTF-8 · Max 2 MiB",
    "Telegram · 未填账号（点击管理该平台账密）": "Telegram · No account (manage credentials)",
    "Telegram 频道运营号": "Telegram Channel Ops Account",
    "Temu 半托管": "Temu Semi-Managed",
    "Temu 半托管本土仓": "Temu Semi-Managed Local Warehouse",
    "Temu 跨境卖家中心": "Temu Cross-Border Seller Center",
    "Terapeak 选品研究": "Terapeak Product Research",
    "TikTok / IG 找达人": "TikTok / IG Creator Finder",
    "TikTok Ads 投流后台": "TikTok Ads Manager",
    "TikTok Shop 卖家中心": "TikTok Shop Seller Center",
    "TikTok Shop 美区/英区小店": "TikTok Shop US / UK Store",
    "TikTok Shop 达人寄样与挂车带货台账": "TikTok Shop Creator Sample & Affiliate Tracker",
    "TikTok · 未填账号（点击管理该平台账密）": "TikTok · No account (manage credentials)",
    "TikTok 创作者后台": "TikTok Studio",
    "TikTok 搜索": "TikTok Search",
    "TikTok 搜索达人/视频": "Search TikTok Creators & Videos",
    "TikTok 新号破冷启动": "TikTok Cold-Start Warm-up",
    "TikTok 新号破冷启动（7 天）": "TikTok Cold-Start Warm-up (7d)",
    "TikTok 美区种草主号": "TikTok US Main Seeding Account",
    "UA-CH 实测": "UA-CH Check",
    "UA-CH 的 platformVersion。留空时，同一系统沿用本机读数，跨系统则留空。": "UA-CH platformVersion. Leave blank to use host OS on same-OS, or omit cross-OS.",
    "UK · 英国站": "UK · United Kingdom",
    "UPDATE groups SET name = ? WHERE id = ? AND name = 'AI · 网页账号池'": "UPDATE groups SET name = ? WHERE id = ? AND name = 'AI · Web Account Pool'",
    "US · 北美站": "US · North America",
    "USPS 物流追踪": "USPS Tracking",
    "User-Agent 可留空，或填写最多 512 个可打印 ASCII 字符，首尾不能有空格。": "Leave User-Agent blank, or enter up to 512 printable ASCII characters without leading or trailing spaces.",
    "User-Agent 最多 512 个字符，请缩短后保存。": "User-Agent must be 512 characters or fewer.",
    "Walmart Connect 广告": "Walmart Connect Ads",
    "Walmart WFS 北美站": "Walmart WFS North America",
    "WebGL 厂商": "WebGL Vendor",
    "WebGL 显卡信息受限": "WebGL GPU info restricted",
    "WebGL 渲染器": "WebGL Renderer",
    "WebRTC 代理保护": "WebRTC Proxy Protection",
    "WebRTC 公网 IP 保护设置": "WebRTC Public IP Leak Protection",
    "WebRTC 公网 IP 格式无效": "Invalid WebRTC public IP format",
    "WebRTC 尚未设为仅走代理，建议在面板加固": "WebRTC isn't set to proxy-only; harden it in the panel",
    "WebRTC 尚未锁代理，存在局域网真实 IP 泄露风险": "WebRTC is not proxy-locked; real LAN IP may leak",
    "WebRTC 已强制走代理 · 语言": "WebRTC forced via proxy · Language",
    "WebRTC 已锁代理 · 时区": "WebRTC proxy-locked · Timezone",
    "WebRTC 提醒": "WebRTC Notice",
    "WebRTC 未锁代理或浏览器语言未对齐海外区域，存在真实地区暴露风险": "WebRTC is not proxy-locked or browser language does not match target region; real location may leak",
    "WebRTC 未锁代理（存在真实/局域网 IP 泄露风险）": "WebRTC not proxy-locked (real/LAN IP leak risk)",
    "WebRTC 防泄露与语言时区": "WebRTC Leak Protection, Language & Timezone",
    "WebSocket 握手校验失败": "WebSocket handshake verification failed",
    "Windows 10/11（跨系统兼容模拟）": "Windows 10/11 (cross-OS emulation)",
    "Windows Desktop (AMD Radeon RX 6600 · 12/16核 / 16GB+)": "Windows Desktop (AMD Radeon RX 6600 · 12/16-core / 16GB+)",
    "Windows Desktop (NVIDIA RTX 3060 · 12/16核 / 16GB+)": "Windows Desktop (NVIDIA RTX 3060 · 12/16-core / 16GB+)",
    "Windows Laptop (Intel Iris Xe · 8/12核 / 16GB)": "Windows Laptop (Intel Iris Xe · 8/12-core / 16GB)",
    "Windows PC (Intel UHD 630 · 6-8核 / 8GB)": "Windows PC (Intel UHD 630 · 6-8-core / 8GB)",
    "Windows 原生真机": "Native Windows Device",
    "X (Twitter) 实时搜索": "X (Twitter) Live Search",
    "X (Twitter) 搜索": "X (Twitter) Search",
    "X · 未填账号（点击管理该平台账密）": "X · No account (manage credentials)",
    "X 创作者后台 | https://x.com/home\nMeta Business | https://business.facebook.com/": "X Studio | https://x.com/home\nMeta Business | https://business.facebook.com/",
    "X 极客开发者官号": "X Geek Developer Official Account",
    "X 防冻结与权重预热": "X Trust & Anti-Freeze Warm-up",
    "X 防冻结与权重预热（7 天）": "X Trust & Anti-Freeze Warm-up (7d)",
    "YouTube · 未填账号（点击管理该平台账密）": "YouTube · No account (manage credentials)",
    "YouTube 搜索": "YouTube Search",
    "YouTube 搜索频道/视频": "Search YouTube Channels & Videos",
    "YouTube 科技评测频道": "YouTube Tech Review Channel",
    "YouTube 频道与 Shorts 预热": "YouTube & Shorts Warm-up",
    "YouTube 频道与 Shorts 预热（7 天）": "YouTube & Shorts Warm-up (7d)",
    "[、，,/\\\\s和与及]+": "[,/&\\\\s]+",
    "[、，,/\\s和与及]+": "(?:[,/\\s&]|\\band\\b)+",
    "[，,]\\\\s*(?:最后告诉我结果怎么样|我看一下|我看看|看看结果)[。！？!?]*$": "[,]\\\\s*(?:let me know how it goes|let me see|let me check|show me the results)[.!?]*$",
    "[，,]\\\\s*然后(?=.{4,})": "[,]\\\\s*then(?=.{4,})",
    "[，,]\\s*(?:最后告诉我结果怎么样|我看一下|我看看|看看结果)[。！？!?]*$": ",\\s*(?:tell me how it turns out|let me take a look|let me see|check the result)[.!?]*$",
    "[，,]\\s*然后(?=.{4,})": ",\\s*\\bthen\\b(?=.{4,})",
    "\\\\b(20\\\\d{2}[-/.年]\\\\d{1,2}[-/.月]\\\\d{1,2}日?)\\\\b": "\\\\b(20\\\\d{2}[-/.]\\\\d{1,2}[-/.]\\\\d{1,2})\\\\b",
    "\\\\b(Remote|Hybrid|New York|San Francisco|London|Berlin|Singapore|Tokyo|深圳|上海|北京|杭州|广州|远程)\\\\b": "\\\\b(Remote|Hybrid|New York|San Francisco|London|Berlin|Singapore|Tokyo|Shenzhen|Shanghai|Beijing|Hangzhou|Guangzhou)\\\\b",
    "\\\\b([1-4]\\\\.\\\\d|5\\\\.0)\\\\s*(?:out of 5|/\\\\s*5|★|stars|星)": "\\\\b([1-4]\\\\.\\\\d|5\\\\.0)\\\\s*(?:out of 5|/\\\\s*5|★|stars?)",
    "\\b(20\\d{2}[-/.年]\\d{1,2}[-/.月]\\d{1,2}日?)\\b": "\\b(20\\d{2}[-/.]\\d{1,2}[-/.]\\d{1,2})\\b",
    "\\b(Remote|Hybrid|New York|San Francisco|London|Berlin|Singapore|Tokyo|深圳|上海|北京|杭州|广州|远程)\\b": "\\b(Remote|Hybrid|New York|San Francisco|London|Berlin|Singapore|Tokyo|Shenzhen|Shanghai|Beijing|Hangzhou|Guangzhou|Work from home)\\b",
    "\\b([1-4]\\.\\d|5\\.0)\\s*(?:out of 5|/\\s*5|★|stars|星)": "\\b([1-4]\\.\\d|5\\.0)\\s*(?:out of 5|/\\s*5|★|stars|star)",
    "] 窗口执行异常：": "] Window execution error: ",
    "^(?:(?:嗯|呃|啊|哦|那个|你好|嗨|请问|麻烦|拜托)[，,、。！!\\\\s]+|(?:请实际执行这一轮|请执行这一轮|请帮我|麻烦帮我|请你帮我|都给我|都帮我|帮我|给我|请你|请)\\\\s*)+": "^(?:(?:um|uh|ah|oh|hey|hello|hi|excuse me|please)[,.!\\\\s]+|(?:please run this round|run this round|please help me|help me|please)\\\\s*)+",
    "^(?:(?:嗯|呃|啊|哦|那个|你好|嗨|请问|麻烦|拜托)[，,、。！!\\s]+|(?:请实际执行这一轮|请执行这一轮|请帮我|麻烦帮我|请你帮我|都给我|都帮我|帮我|给我|请你|请)\\s*)+": "^(?:(?:um|uh|ah|oh|well|hello|hi|excuse me|please|kindly)[,.!\\s]+|(?:please actually execute this round|please execute this round|please help me|could you please help me|please could you help me|all for me|all help me|help me|for me|could you|please)\\b\\s*)+",
    "^(\\\\d+(?:\\\\.\\\\d+)?)\\\\s*([KMBW万]?)$": "^(\\\\d+(?:\\\\.\\\\d+)?)\\\\s*([KMBW]?)$",
    "^(\\\\d+\\\\s*个窗口)呢[，,、\\\\s]*(?:就是)?\\\\s*(?:都给我|给我|都帮我|帮我)?\\\\s*": "^(\\\\d+\\\\s*windows?)[,\\\\s]*(?:just)?\\\\s*(?:please|help me)?\\\\s*",
    "^(\\d+(?:\\.\\d+)?)\\s*([KMBW万]?)$": "^(\\d+(?:\\.\\d+)?)\\s*([KMBWw]?)$",
    "^(\\d+\\s*个窗口)呢[，,、\\s]*(?:就是)?\\s*(?:都给我|给我|都帮我|帮我)?\\s*": "^(\\d+\\s*windows?)(?:\\s*(?:well|then))?[,\\s]*(?:just)?\\s*(?:all for me|for me|all help me|help me)?\\s*",
    "^(请|帮我)?(提取|抓取|找出|汇总|整理)(页面(里|中|内)的?)?": "^(please|help me)?\\\\s*(extract|scrape|find|summarize|organize)\\\\s*(?:on|from\\\\s+(?:the\\\\s+)?page)?",
    "` 拟人逐字输入内容（约": "` human-like character typing (~",
    "` 拟人逐字输入文案": "` human-like character typing text",
    "action 须为 back、forward 或 reload": "action must be back, forward, or reload",
    "click 需要提供 selector 或 (x, y) 坐标": "click requires selector or (x, y) coordinates",
    "disabled aria-label=\"正在处理\"": "disabled aria-label=\"Processing\"",
    "drag 需要提供 source_selector 或 (source_x, source_y)": "drag requires source_selector or (source_x, source_y)",
    "drag 需要提供 target_selector 或 (target_x, target_y)": "drag requires target_selector or (target_x, target_y)",
    "fill 需要提供 selector": "fill requires selector",
    "gpt-4o-mini (示例)": "gpt-4o-mini (example)",
    "hover 需要提供 selector 或 (x, y) 坐标": "hover requires selector or (x, y) coordinates",
    "https:// 飞书/钉钉/Slack/n8n 回调地址": "https:// Feishu / DingTalk / Slack / n8n Webhook URL",
    "https://www.tiktok.com/@creator_one\n或使用自动翻页：https://example.com/list?page={1..5}": "https://www.tiktok.com/@creator_one\nOr auto-paginate: https://example.com/list?page={1..5}",
    "https://用户名:密码@主机:端口": "https://user:pass@host:port",
    "ipify + 本地离线库": "ipify + Local Offline DB",
    "macOS 原生真机": "Native macOS Device",
    "move 需要提供 x 和 y 坐标": "move requires x and y coordinates",
    "ms），可能影响视频上传与推荐流加载": "ms), which may affect video uploads and feed loading",
    "profile_ids 须为数组": "profile_ids must be an array",
    "proxies 不能为空": "proxies cannot be empty",
    "r/selfhosted 与 r/LocalLLaMA 资深开发者 (u/quant_builder)。回复真诚务实、先给复现数据与代码思路，绝不发硬广链接。": "Senior developer on r/selfhosted and r/LocalLLaMA (u/quant_builder). Keep replies genuine and practical—lead with reproducible benchmarks and code ideas, never post promotional links.",
    "requested_fields 最多可包含 12 个标签": "requested_fields can contain at most 12 labels",
    "sk-…（本地 Ollama 可填 local）": "sk-… (enter \"local\" for Ollama)",
    "sk-…（留空保持已存密钥）": "sk-… (leave blank to keep saved key)",
    "socks5://主机:端口": "socks5://host:port",
    "state 须为 visible、attached 或 hidden": "state must be visible, attached, or hidden",
    "s）：当前 URL=": "s): current URL=",
    "text_offset 必须为非负安全整数": "text_offset must be a non-negative safe integer",
    "token 无效": "Invalid token",
    "wait_for 需提供 selector、text 或 url_contains 至少一项": "wait_for requires at least one of selector, text, or url_contains",
    "wait_until 须为 none、domcontentloaded 或 load": "wait_until must be none, domcontentloaded, or load",
    "}${result.skipped ? `，跳过 ${result.skipped}` :": "}${result.skipped ? `, skipped ${result.skipped}` :",
    "±抖动分": "±Jitter (min)",
    "· 兴趣词：": "· Interests: ",
    "· 已休眠省内存": "· Hibernated",
    "· 已自动休眠换出释放内存": "· Auto-slept and paged out to free memory",
    "· 已配": "· Configured",
    "· 常驻": "· Pinned",
    "· 店铺": "· Store",
    "· 当前选中": "· Selected",
    "· 打开先测IP": "· Check IP on launch",
    "· 抓取时间：": "· Scraped at: ",
    "· 时区": "· Timezone",
    "· 未填账号": "· No account",
    "· 状态:": "· Status:",
    "· 粉丝": "· Followers",
    "· 自定义": "· Custom",
    "· 语言": "· Language",
    "· 账号与 2FA 验证": "· Account & 2FA",
    "· 跨境店铺已排除": "· Cross-border stores excluded",
    "· 运行中": "· Running",
    "· 近7天曝光": "· 7d Impressions",
    "≈ ¥0.00 / 单": "≈ ¥0.00 / order",
    "≠ 当前": "≠ Current",
    "≠ 锁定": "≠ Locked",
    "⚠️ 检测通过（含提示项）": "⚠️ Passed (with warnings)",
    "⚡ 一键加固": "⚡ One-Click Harden",
    "⚡ 一键加固指纹": "⚡ Harden Fingerprint",
    "⛔ 代理 IP 异常 · 已禁止跳转": "⛔ Proxy IP error · Navigation blocked",
    "⛔ 代理 IP 异常 · 已禁止进入后台": "⛔ Proxy IP error · Dashboard blocked",
    "⛔ 代理异常已拦截，保护店铺安全": "⛔ Proxy error blocked to protect store",
    "⛔ 未绑代理 IP · 已禁止跳转": "⛔ No proxy IP · Navigation blocked",
    "✅ 代理 IP 与网络检测全部正常": "✅ Proxy IP & network checks passed",
    "✓ 代理 IP 检测正常": "✓ Proxy IP OK",
    "✓ 代理连通": "✓ Proxy connected",
    "✓ 多店防撞 IP": "✓ Unique IP",
    "✓ 宽带 / 机房": "✓ ISP / Datacenter",
    "✓ 已抓取入库：": "✓ Captured & saved: ",
    "✓ 时区/WebRTC": "✓ Timezone / WebRTC",
    "✓ 未与现有店铺撞 IP": "✓ No IP collision with existing stores",
    "✨ AI 按要求自由提取（任意网站通用）": "✨ AI Freeform Extract (works on any site)",
    "。代理列表刷新失败，请稍后刷新。": ". Failed to refresh proxy list. Try again later.",
    "。此次未导入任何环境。": ". No profiles were imported.",
    "「打开店铺前先测 IP」安全起始页效果预览": "\"Check IP Before Launch\" Safe Start Page Preview",
    "」共用代理 IP": "\" shares a proxy IP",
    "」冲突": "\" conflict",
    "」去抓取前台竞品/跟卖页，请选择普通买家侦察号": "\" to scrape storefront competitor/hijacker pages; please select a regular buyer scout account",
    "」尚未启动，请先打开窗口后再填入": "\" is not running; open the window first before filling",
    "」尚未运行，请先打开窗口": "\" is not running; open the window first",
    "」已就绪": "\" is ready",
    "」已标记为法人主账号。": "\" marked as legal-entity master account.",
    "」当前处于阶梯养号 Day": "\" is currently on stepped warmup Day",
    "」执行定时任务：": "\" running scheduled task: ",
    "」重复共用，禁止多店使用同一个 IP": "\" — multiple stores must not share the same IP",
    "【定时任务权限约束：仅授予只读浏览权限，禁止点击修改页面状态或输入提交内容】": "[Scheduled Task Permission Constraint: Read-only browsing only; clicking to mutate page state or typing/submitting content is prohibited]",
    "【定时任务权限约束：允许浏览与普通交互，高敏发布/提交动作需暂停待人工确认】": "[Scheduled Task Permission Constraint: Browsing and standard interactions allowed; high-risk publish/submit actions must pause for human confirmation]",
    "【采集流转 ·": "[Scrape Pipeline ·",
    "【采集流转线索】": "[Scraped Pipeline Leads]",
    "一": "—",
    "一店一固定代理 IP、测试宽带/机房 IP 与老店 Cookie 免登录导入": "Dedicated static proxy per store, ISP/datacenter IP check, and Cookie import for instant login",
    "一店一固定代理 IP：没绑代理禁止打开、防止多店共用同一个 IP、自动生成卖家 2FA 验证码": "Dedicated static proxy per store: block launch without proxy, prevent shared IPs, and auto-generate seller 2FA codes",
    "一次最多操作 500 个环境": "Up to 500 profiles can be operated on at once",
    "一次框选或拖入多个视频 (.mp4/.mov)、图片与同名 .txt/.md 文案": "Select or drop multiple videos (.mp4/.mov), images, and matching .txt/.md captions",
    "一致": "Match",
    "一键下载并安装": "Download & Install",
    "一键下载并更新": "Download & Update",
    "一键休眠全部闲置窗": "Hibernate All Idle",
    "一键入库并绑定锁死 IP": "Save & Pin Exit IP",
    "一键加固该窗口": "Harden Profile",
    "一键建店": "Quick Store",
    "一键排列打开的浏览器窗口": "Tile Open Windows",
    "一键新建 ${esc(c.label)} 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create ${esc(c.label)} Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 ${esc(c.label)} 防封窗口": "Create ${esc(c.label)} Anti-Ban Profile",
    "一键新建 Amazon 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create Amazon Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 ChatGPT 防封窗口": "Create ChatGPT Anti-Ban Profile",
    "一键新建 Claude 防封窗口": "Create Claude Anti-Ban Profile",
    "一键新建 DeepSeek 防封窗口": "Create DeepSeek Anti-Ban Profile",
    "一键新建 Etsy 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create Etsy Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 Gemini 防封窗口": "Create Gemini Anti-Ban Profile",
    "一键新建 Grok 防封窗口": "Create Grok Anti-Ban Profile",
    "一键新建 Perplexity 防封窗口": "Create Perplexity Anti-Ban Profile",
    "一键新建 Shopee 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create Shopee Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 Shopify 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create Shopify Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 Temu 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create Temu Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 TikTok Shop 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create TikTok Shop Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 Walmart 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create Walmart Store Profile (pre-launch IP check & seller bookmarks)",
    "一键新建 eBay 店铺窗口（默认打开前先测 IP 并内置卖家书签栏）": "Create eBay Store Profile (pre-launch IP check & seller bookmarks)",
    "一键检测全部 AI 窗口的代理连通、IP 类型与防降智指纹": "Check proxy, IP type, and anti-throttle fingerprints for all AI profiles",
    "一键测试所有店铺的代理 IP 是否连通、是否撞 IP": "Test proxy connectivity and IP uniqueness across all stores",
    "一键生成自洽指纹窗口": "Generate Consistent Fingerprint",
    "一键生成自洽真实指纹画像": "Generate realistic fingerprint",
    "一键错峰排入月历": "Stagger into calendar",
    "万": "10K",
    "三": "Wed",
    "上一页": "Previous",
    "上个月": "Last month",
    "上传的素材文件为空": "Uploaded media file is empty",
    "上次会话已失效": "Previous session has expired",
    "上次启动版本": "Last launched version",
    "上次成功启动的浏览器内核版本": "Last launched browser kernel version",
    "上次检测识别为云服务器机房 IP (${esc(lpf.isp_org ||": "Last check detected a cloud/datacenter IP (${esc(lpf.isp_org ||",
    "上次版本": "Previous version",
    "上海": "Shanghai",
    "上游代理拒绝 CONNECT（": "Upstream proxy rejected CONNECT (",
    "下一页": "Next",
    "下个月": "Next month",
    "下拉 2 屏（推荐）": "Scroll 2 screens (Recommended)",
    "下次启动时自动恢复上次正常关闭前保留的标签页。": "Automatically restore tabs from your last normal exit on next launch.",
    "下次启动生效。最多 512 个可打印 ASCII 字符。Client Hints 由 Chromium 处理。": "Takes effect on next launch. Up to 512 printable ASCII characters. Client Hints are handled by Chromium.",
    "下载新版本安装包": "Download update installer",
    "下载更新失败": "Failed to download update",
    "下载更新失败，请重试或点击「版本详情」手动下载": "Update download failed. Retry or click \"Release details\" to download manually.",
    "不一致": "Mismatch",
    "不使用代理（直连模式）": "No proxy (Direct)",
    "不包含": "Excludes",
    "不可用：": "Unavailable: ",
    "不好用": "Not useful",
    "不指定特定店铺窗口": "No specific store profile",
    "不指定（仅日历备忘）": "Unassigned (Calendar note only)",
    "不指定（公用买家侦察）": "Unassigned (Shared Buyer Scout)",
    "不指定（公用）": "Unassigned (Shared)",
    "不支持带区域标识的 IPv6 地址": "IPv6 addresses with zone IDs are not supported",
    "不支持的 AI 网页平台：": "Unsupported AI web platform: ",
    "不支持的 CRX 头部编码": "Unsupported CRX header encoding",
    "不支持的 CRX 扩展格式版本（v": "Unsupported CRX extension format version (v",
    "不支持的 Chromium 启动窗口大小": "Unsupported Chromium startup window size",
    "不支持的 Chromium 屏幕预设": "Unsupported Chromium screen preset",
    "不支持的 Chromium 平台预设": "Unsupported Chromium platform preset",
    "不支持的 Chromium 时区": "Unsupported Chromium timezone",
    "不支持的 Chromium 显卡预设": "Unsupported Chromium GPU preset",
    "不支持的 Chromium 语言": "Unsupported Chromium language",
    "不支持的 JavaScript 堆内存设置": "Unsupported JavaScript heap memory setting",
    "不支持的 TOTP 哈希算法：": "Unsupported TOTP hash algorithm: ",
    "不支持的代理协议：": "Unsupported proxy protocol: ",
    "不支持的任务动作：": "Unsupported task action: ",
    "不支持的任务类型": "Unsupported task type",
    "不支持的执行确认模式：": "Unsupported execution confirmation mode: ",
    "不支持的按键名称：": "Unsupported key name: ",
    "不支持的控制动作：": "Unsupported control action: ",
    "不支持的操作": "Unsupported operation",
    "不支持的模型服务商：": "Unsupported model provider: ",
    "不支持的浏览器内核或字体访问设置": "Unsupported browser engine or font access setting",
    "不支持的渲染进程数量": "Unsupported renderer process count",
    "不支持的画像系统类型，可选 auto / macos / windows / linux / android / ios": "Unsupported profile OS type; choose from auto / macos / windows / linux / android / ios",
    "不支持的社媒平台标识：": "Unsupported social platform ID: ",
    "不支持的社媒素材格式 '": "Unsupported social media format '",
    "不支持的群控动作：": "Unsupported group-control action: ",
    "不支持的设备内存容量": "Unsupported device memory size",
    "不支持的逻辑处理器数量": "Unsupported logical CPU core count",
    "不是有效的 zip 备份文件": "Not a valid zip backup file",
    "不是有效的扩展压缩包（支持 .crx / .zip）": "Not a valid extension archive (.crx / .zip supported)",
    "不是有效的浏览器扩展（缺少 manifest.json）": "Not a valid browser extension (missing manifest.json)",
    "不滚屏（静态网页）": "No scroll (Static page)",
    "不点进子页（仅抓搜索列表）": "Stay on search results (Skip detail pages)",
    "不绑定特定窗口": "No bound profile",
    "不能从自己同步": "Cannot sync from itself",
    "不选（使用下方粘贴的新代理串测试）": "None (Test with pasted proxy string below)",
    "不限": "Unlimited",
    "与同平台其他窗口共用同一代理 IP": "Shares the same proxy IP with another window on the same platform",
    "与同平台窗口「": "Same-platform window \"",
    "与本地存储": "& local storage",
    "专属佣金比例 (%)": "Custom commission (%)",
    "东京": "Tokyo",
    "两步验证 2FA 密钥（Base32 或 otpauth:// 链接）": "2FA Secret Key (Base32 or otpauth:// URI)",
    "严格模式下代理必须先检测通过": "Proxy must pass check first in strict mode",
    "严防秒封 · 禁泄真实 IP": "Anti-Ban · No Real IP Leaks",
    "个": "items",
    "个不同窗口，更多窗口须分批全部读取。若字段未出现且 next_text_offset 非空，并发调用 snapshot_page，用各窗返回的 target_id 和偏移续读同一标签页。滚动不会翻动正文分页。页面读取数与截图数分开计数，两者均不表示字段已读全。": " different windows; read remaining windows in batches. If fields are missing and next_text_offset is non-empty, call snapshot_page concurrently using each window's returned target_id and offset to continue reading the same tab. Scrolling does not advance text pagination. Page read count and screenshot count are tracked separately; neither indicates all fields have been read.",
    "个不同窗口，超过单批上限。请分批读取，每批最多": " different windows, exceeding the batch limit. Read in batches of at most ",
    "个交互元素）": " interactive elements)",
    "个分组": "groups",
    "个匹配窗口": " matching windows",
    "个历史交互元素": " historical interactive elements",
    "个字符（零剪贴板粘贴事件）": " chars (zero clipboard paste events)",
    "个实例": "instances",
    "个已不存在，请刷新后重新选择": " no longer exist; refresh and select again",
    "个扩展包": "extensions",
    "个指定站点": " specified sites",
    "个本地素材": " local assets",
    "个浏览器窗口": " browser windows",
    "个渲染进程": "renderer processes",
    "个环境": "profiles",
    "个环境在运行，请先关闭": " profiles are running; close them first",
    "个环境在运行，请先关闭再导出登录态": " profiles are running; close them before exporting login state",
    "个矩阵号": "matrix accounts",
    "个窗口": " windows",
    "个窗口。": " windows.",
    "个窗口的页面，已获取": " window pages, fetched ",
    "个窗口）": " windows)",
    "个站点）": " sites)",
    "个网址动作流": " URL action flows",
    "个进程": "processes",
    "中期活跃：搜索兴趣词并执行": "Mid-stage activity: search interests and run ",
    "为指定停止状态的窗口切换直连模式或直接解析绑定一段购买的代理（如 curl -U ... -x ...）。": "Switch a stopped window to direct connection or parse and bind a purchased proxy string (e.g., curl -U ... -x ...).",
    "为指定浏览器窗口保存或更新独立长期记忆（例如用户交代的账号人设、标准作业流程 SOP、发帖语言风格、赛道标签、运营禁忌或重要状态）。不同窗口的记忆完全独立隔离。": "Save or update isolated long-term memory for a specific browser window (e.g., user-specified account persona, SOP, posting style, niche tags, operational restrictions, or key states). Memory is strictly isolated per window.",
    "为第一个 Moltskin Chromium 环境命名，或一键生成自洽指纹画像。": "Name your first Moltskin Chromium profile, or generate a consistent fingerprint.",
    "为该店铺绑定独立的静态住宅或本土宽带代理 IP": "Bind a dedicated static residential or local ISP proxy IP to this store",
    "主力店": "Main Store",
    "主力时段": "Peak Hours",
    "主控窗口尚未运行，请先打开主控窗口": "Master window is not running; open the master window first",
    "主控窗口已关闭，同步自动暂停": "Master window closed; sync paused automatically",
    "主控窗口（Master · 须已打开）": "Master window (Master · Must be open)",
    "主机": "Host",
    "主机:端口:用户名:密码": "host:port:user:pass",
    "主机名或 IP 地址无效": "Invalid hostname or IP address",
    "主机格式无效": "Invalid host format",
    "主要频道": "Main Channel",
    "主页简介": "Profile bio",
    "书签地址必须以 http:// 或 https:// 开头：": "Bookmark URL must start with http:// or https://: ",
    "书签已添加，下次打开窗口自动生效": "Bookmark added. Applies on next launch.",
    "书签栏": "Bookmarks Bar",
    "书签栏根目录": "Bookmarks bar root",
    "买家侦察窗口（已自动过滤主力店铺号）": "Buyer scout profile (main store accounts auto-filtered)",
    "买家差评 / 站内信原文（系统自动生成 100% 平台合规售后安抚回复）": "Buyer review / message (generates a 100% policy-compliant reply)",
    "买家昵称 · 评分星级": "Buyer name · Rating",
    "二": "Tue",
    "亏损不可投": "Unprofitable (Do not run ads)",
    "云服务器 / 机房 IP": "Cloud Server / Datacenter IP",
    "互动巡检": "Engagement patrol",
    "互动热度": "Engagement",
    "互动积累：": "Engagement buildup:",
    "互动通知页时间片巡检": "Time-sliced inspection of engagement notifications",
    "五": "Fri",
    "五星返现": "5-star cashback",
    "五项检测全部正常": "All 5 checks passed",
    "五项检测全部通过": "All 5 checks passed",
    "亚太": "APAC",
    "亚太原生": "APAC native",
    "交互 · 发帖拦截": "Interactive · Post Guard",
    "仅支持 HTTP、HTTPS、SOCKS5": "Only HTTP, HTTPS, and SOCKS5 supported",
    "仅支持 otpauth://totp/ 动态口令格式": "Only otpauth://totp/ TOTP URI format is supported",
    "仅限打开网页、滚动浏览与读取内容快照": "Open pages, scroll, and capture snapshots only",
    "今天": "Today",
    "今日 0 / 20K": "Today 0 / 20K",
    "今日打开次数已达上限（": "Daily open limit reached (",
    "从 JSON 导入": "Import from JSON",
    "从其他环境复制 Cookie": "Copy cookies from another profile",
    "从列表移出（保留原窗口）": "Remove from list (keep profile)",
    "从右侧展开 AI 中控栏 (⌘J)": "Expand AI sidebar (⌘J)",
    "从右侧拉出 AI 中控栏 (⌘J)": "Open AI sidebar (⌘J)",
    "从回收站恢复": "Restore from Trash",
    "从店铺列表移出（保留原浏览器窗口）": "Remove from store list (keep browser profile)",
    "从当前已打开的社媒窗口自动读取粉丝数": "Auto-read follower count from open social window",
    "从未打开": "Never opened",
    "代": "PX",
    "代理 IP 与防关联保护": "Proxy IP & anti-association",
    "代理 IP 检测": "Proxy IP check",
    "代理 IP、运营商、时区与 WebRTC 均正常，可放心进入卖家后台。": "Proxy IP, ISP, timezone, and WebRTC look clean. Safe to open Seller Central.",
    "代理/出口 IP 与「": "Proxy/exit IP and \"",
    "代理IP管理（从代理库选择）": "Proxy manager (select from pool)",
    "代理不可用": "Proxy unavailable",
    "代理不可用，请先重新检测": "Proxy unavailable, please recheck first",
    "代理不可用：": "Proxy unavailable:",
    "代理不存在": "Proxy not found",
    "代理与出口地区": "Proxy & exit region",
    "代理主机": "Proxy host",
    "代理主机 *": "Proxy host *",
    "代理主机（如 isp.decodo.com）": "Proxy host (e.g., isp.decodo.com)",
    "代理出口 IP 已漂移（当前": "Proxy exit IP drifted (current",
    "代理出口地区缺少可用的时区或语言": "Proxy exit region is missing an available timezone or language",
    "代理出口时区": "Proxy exit timezone",
    "代理可用": "Proxy available",
    "代理国家 (": "Proxy country (",
    "代理国家与站点对齐": "Proxy Country & Site Alignment",
    "代理地址格式无效，请检查主机与端口": "Invalid proxy address format, please check host and port",
    "代理备注名称": "Proxy label",
    "代理定位拟真": "Proxy geolocation spoofing",
    "代理密码无法解密，请重新填写": "Unable to decrypt proxy password, please re-enter it",
    "代理密码（可选）": "Proxy password (optional)",
    "代理密钥文件为空": "Proxy key file is empty",
    "代理密钥无效": "Invalid proxy key",
    "代理尚未检测出口 IP (": "Proxy exit IP not checked yet (",
    "代理巡检": "Proxy patrol",
    "代理已更新": "Proxy updated",
    "代理已连通，请留意上方黄色提示项后再进入卖家后台。": "Proxy connected. Review the yellow warnings above before opening Seller Central.",
    "代理延迟偏高（": "High proxy latency (",
    "代理异常": "Proxy error",
    "代理恢复连通后自动识别家庭宽带 ISP 或机房云服务器 IP": "Automatically detect residential ISP or datacenter cloud IP once proxy connectivity recovers",
    "代理探测失败": "Proxy probe failed",
    "代理未连通": "Proxy disconnected",
    "代理条目必须为对象": "Proxy entry must be an object",
    "代理格式无效": "Invalid proxy format",
    "代理格式无效，需要包含主机和端口（如 host:port 或 host:port:user:pass）": "Invalid proxy format; must include host and port (e.g., host:port or host:port:user:pass)",
    "代理模式": "Proxy mode",
    "代理池中已存在": "Already exists in proxy pool",
    "代理池分配": "Pool allocation",
    "代理池定时测速巡检": "Scheduled proxy pool speed check",
    "代理池概况": "Proxy pool overview",
    "代理池连通性与 IP 巡检": "Proxy pool connectivity & IP check",
    "代理端口": "Proxy port",
    "代理端口必须在 1–65535 之间": "Proxy port must be between 1–65535",
    "代理端口必须是 1–65535 的整数": "Proxy port must be an integer between 1–65535",
    "代理端口必须是整数": "Proxy port must be an integer",
    "代理端口范围无效": "Invalid proxy port range",
    "代理端口须在 1 至 65535 之间": "Proxy port must be between 1 and 65535",
    "代理类型": "Proxy type",
    "代理网址格式错误，需要主机和端口": "Invalid proxy URL: host and port required",
    "代理网址缺少用户名": "Proxy URL is missing username",
    "代理记录不存在": "Proxy record not found",
    "代理账号或密码包含无效控制字符": "Proxy username or password contains invalid control characters",
    "代理账号（可选）": "Proxy username (optional)",
    "代理连接失败": "Proxy connection failed",
    "代理连接失败：": "Proxy connection failed:",
    "代理连通": "Proxy connected",
    "代理连通与 IP": "Proxy connectivity & IP",
    "代理连通与出口地区": "Proxy connectivity & exit region",
    "代理连通后自动识别家庭宽带 ISP 或云服务器机房 IP": "Automatically detect residential ISP or cloud datacenter IP once proxy connects",
    "代理通信正常": "Proxy connected",
    "代理通信正常（当前查询源未返回运营商名称）": "Proxy connected (lookup provider did not return ISP name)",
    "代理通道异常（状态：": "Proxy tunnel error (status:",
    "以惯性衰减滚轮上下滑动页面浏览内容。": "Scroll up or down with inertia-decayed wheel motion to browse page content.",
    "以真人双字母组击键节奏逐字输入贴文、评论或表单内容（零 paste 剪贴板事件；支持用户在确认卡片中直接在线微调文案）。": "Type post, comment, or form text character-by-character with human digraph keystroke cadence (zero paste clipboard events; supports inline text edits directly in the confirmation card).",
    "价格": "Price",
    "价格列表": "Price list",
    "任务不存在": "Task not found",
    "任务不存在或已过期": "Task does not exist or has expired",
    "任务内容": "Task details",
    "任务动作类型": "Action type",
    "任务名称": "Task name",
    "任务名称 / 采集类型": "Task name / Scrape type",
    "任务名称（选填，留空自动命名）": "Task name (optional, auto-named if blank)",
    "任务完成后窗口处理": "After task completes",
    "任务执行权限授权（细粒度控制无人值守操作边界）": "Execution permissions (fine-grained unattended boundaries)",
    "任务正在执行中": "Task is running",
    "仿真人工打字内容（若选「逐窗口分发不同文案」，每行对应 1 个窗口，防止多号文案雷同）": "Human-like typing text (if \"Per-profile text\" is selected, 1 line per profile to avoid duplicates)",
    "仿真人工输入（规避 Ctrl+V 粘贴检测）": "Human-like typing (bypasses paste detection)",
    "仿真真人逐字输入 ·": "Human-like typing ·",
    "仿真输入的文本不能为空": "Simulated input text cannot be empty",
    "企业官网 / 黄页找客户邮箱与电话": "Find B2B emails & phones from sites/directories",
    "企业官网 / 黄页找联系方式": "Find contacts on company site / directory",
    "企业官网 / 黄页联系方式": "Company site / directory contacts",
    "企业官网与目录深挖联系方式": "Deep contact lookup on sites & directories",
    "企业邮箱请在上方「基础设置 → 启动页」填写贵司邮箱登录网址": "For work email, set your webmail URL in \"General → Startup page\" above",
    "休眠": "Sleep",
    "休眠释放内存": "Sleep to free memory",
    "优先沿用窗口已绑定的养号计划（未绑定则默认 TikTok 7 天）": "Uses the profile's bound warmup plan first (defaults to TikTok 7-day if unbound)",
    "会话": "Session",
    "会话不存在": "Session not found",
    "会话开始": "Session started",
    "会话异常": "Session error",
    "会话结束": "Session ended",
    "伦敦": "London",
    "位": "people",
    "位于受限地区 (": "Located in restricted region (",
    "位数": "Digits",
    "位置已阻止": "Location blocked",
    "低熵稳态 · 独立检索域": "Low-entropy steady state · Isolated search scope",
    "作用范围": "Scope",
    "作者账号": "Author account",
    "你好": "Hello",
    "你好。需要我做什么": "Hello. What can I help you with?",
    "你是网页结构化数据提取助手。请严格根据用户的提取要求，从给定的网页标题与正文中提取信息，仅输出一个扁平的 JSON 对象（不要 Markdown 代码块，键名用简洁中文）。": "You are a structured web data extraction assistant. Strictly follow the user's extraction requirements to extract information from the given page title and body, and output only a single flat JSON object (no Markdown code blocks, use concise Chinese keys).",
    "使用模版": "Use template",
    "使用窗口与省内存设置": "Profile & memory saver settings",
    "使用费茨定律与三次贝塞尔拟人鼠标曲线点击页面元素。注意：点击最终「发布/Post/Tweet/发送/提交」按钮时，purpose 必须传 'publish_or_submit'！": "Click page elements using Fitts's law and cubic Bezier human-like mouse curves. Note: when clicking the final \"Publish/Post/Tweet/Send/Submit\" button, purpose must be set to 'publish_or_submit'!",
    "使用非店铺普通买家侦察号核验前台价格与跟卖卖家，严禁动用主力店铺环境访问竞品链接": "Use a non-seller buyer scout profile to check storefront prices & hijackers; never visit competitor links from main store profiles",
    "例如 -118.2437": "e.g., -118.2437",
    "例如 114-3920184-8821015": "e.g., 114-3920184-8821015",
    "例如 12合1雷电4拓展坞": "e.g., 12-in-1 Thunderbolt 4 Dock",
    "例如 15.4.1": "e.g., 15.4.1",
    "例如 34.0522": "e.g., 34.0522",
    "例如 3C 出海 / SaaS 工具": "e.g., Consumer Electronics / SaaS Tools",
    "例如 940011189922384719": "e.g., 940011189922384719",
    "例如 @anker_official": "e.g., @anker_official",
    "例如 @handle 或 user@example.com": "e.g., @handle or user@example.com",
    "例如 @ops_director_eu": "e.g., @ops_director_eu",
    "例如 @tech_setup_daily": "e.g., @tech_setup_daily",
    "例如 Alex M.": "e.g., Alex M.",
    "例如 B0CX92M8LP": "e.g., B0CX92M8LP",
    "例如 JBSWY3DPEHPK3PXP": "e.g., JBSWY3DPEHPK3PXP",
    "例如 JBSWY3DPEHPK3PXP 或 otpauth://…": "e.g., JBSWY3DPEHPK3PXP or otpauth://…",
    "例如 ShenZhenXYZ Mart": "e.g., ShenZhenXYZ Mart",
    "例如 Thunderbolt 4 Aluminum 12-in-1 Desktop Dock": "e.g., Thunderbolt 4 Aluminum 12-in-1 Desktop Dock",
    "例如 gpt-4o / claude-sonnet-4-20250514 / ep-2026xxxx / qwen-max": "e.g., gpt-4o / claude-sonnet-4-20250514 / ep-2026xxxx / qwen-max",
    "例如 seller@brandstore.com": "e.g., seller@brandstore.com",
    "例如 textarea 或 [contenteditable=\"true\"]": "e.g., textarea or [contenteditable=\"true\"]",
    "例如 wholesale / pricing / automation": "e.g., wholesale / pricing / automation",
    "例如 磁吸无线充桌面支架 Magsafe Stand": "e.g., MagSafe Wireless Charging Stand",
    "例如 美国 · 48.45.79.140": "e.g., US · 48.45.79.140",
    "例如：\nportable monitor distributor email\nminimalist desk setup creator": "e.g.,\nportable monitor distributor email\nminimalist desk setup creator",
    "例如：Claude · 美西静态住宅稳态窗": "e.g., Claude · US-West Static Residential",
    "例如：Facebook 公共主页养号": "e.g., Facebook Page Warm-up",
    "例如：Hi, could you share enterprise pricing and MOQ for 50+ accounts?": "e.g., Hi, could you share enterprise pricing and MOQ for 50+ accounts?",
    "例如：PrimeGear · 北美站": "e.g., PrimeGear · North America",
    "例如：The USB-C cable stopped charging my MacBook after 3 days, very disappointed.": "e.g., The USB-C cable stopped charging my MacBook after 3 days, very disappointed.",
    "例如：TikTok 美区主号 / Shopify 后台": "e.g., TikTok US Main / Shopify Admin",
    "例如：home decor, craft（留空直接刷推荐流）": "e.g., home decor, craft (leave blank to browse For You feed)",
    "例如：socks5://user:pass@38.150.12.88:1080 或 isp.decodo.com:10001:user:pass": "e.g., socks5://user:pass@38.150.12.88:1080 or isp.decodo.com:10001:user:pass",
    "例如：店铺-菲律宾-01": "e.g., Store-PH-01",
    "例如：打开主页检查是否有新的未读私信或系统通知，提取前 5 条动态标题并汇总结果": "e.g., Open homepage, check for unread DMs or notifications, extract top 5 post titles, and summarize",
    "例如：每日早间 AI 巡检未读私信": "e.g., Daily morning AI unread DM check",
    "例如：美区晚高峰新品实测短视频 / 周五多图干货合集": "e.g., US evening peak product review video / Friday tips carousel",
    "依次打开指定网址列表、停留滑动、自动点击签到或拟人填表，并支持推送结果至 Webhook": "Visit URLs sequentially, dwell & scroll, auto check-in or fill forms human-like, with optional Webhook push",
    "依次访问的目标网址（每行一个 https://）": "Target URLs to visit (one https:// per line)",
    "保存 (Enter)": "Save (Enter)",
    "保存中…": "Saving…",
    "保存任务": "Save task",
    "保存修改": "Save changes",
    "保存分组": "Save group",
    "保存到选品立项表": "Save to product pipeline",
    "保存卖家后台账号密码与 2FA 密钥（支持行内自动刷新 6 位验证码与一键填入）": "Save Seller Central credentials & 2FA secret (inline 6-digit TOTP & 1-click autofill)",
    "保存定时任务": "Save schedule",
    "保存定时发帖": "Save scheduled post",
    "保存寄样记录": "Save sample log",
    "保存干净 Markdown 正文（可导 .md）": "Save clean Markdown body (exportable as .md)",
    "保存并启用": "Save & enable",
    "保存店铺配置": "Save store config",
    "保存成员归属": "Save member assignment",
    "保存标题": "Save title",
    "保存模版": "Save template",
    "保存策略": "Save policy",
    "保存网页快照截图留档（可随时查看）": "Save page snapshot screenshot for review",
    "保持常驻": "Keep Pinned",
    "保持窗口打开": "Keep window open",
    "保持窗口继续运行": "Keep window running",
    "保险箱": "Vault",
    "保险箱一键填入": "Autofill from Vault",
    "修改": "Edit",
    "修改代理": "Edit proxy",
    "修改代理前请先关闭该浏览器窗口": "Close this browser profile window before modifying its proxy",
    "修改会在下次启动这个窗口时生效。": "Changes take effect on next profile launch.",
    "修改分组": "Edit group",
    "修改环境": "Edit profile",
    "修改窗口代理设置 ·": "Edit profile proxy ·",
    "修改第 ${row.line} 行": "Edit line ${row.line}",
    "候选窗口的 profile_id 列表": "List of candidate profile_id values",
    "停止": "Stop",
    "停止实时同步": "Stop live sync",
    "停止生成": "Stop generating",
    "像素噪声": "Pixel noise",
    "像素噪声 · 音频噪声": "Pixel noise · Audio noise",
    "允许打开网址、拟人滚动与提取页面快照": "Allow opening URLs, human-like scrolling, and capturing page snapshots",
    "允许点击与拟人输入，高敏发布自动拦截待审": "Allows clicks and human-like typing; high-risk posts pause for review",
    "允许点击按钮、填写表单与填入托管账密": "Allow clicking buttons, filling forms, and autofilling vault credentials",
    "允许直接发布帖子或提交表单，不暂停等人工审批": "Allow publishing posts or submitting forms directly without manual approval",
    "先在「我的跨境店铺」创建店铺窗口，即可在此测试和查看各店代理状态": "Create a store profile in \"My Cross-Border Stores\" first to test and monitor proxy status here",
    "先看 IP 通不通，再进卖家后台": "Check IP status before opening Seller Central",
    "全局与分组书签预设（启动窗口自动挂载书签栏）": "Global & group bookmark presets (auto-mounted on launch)",
    "全球社媒活跃轨迹（Wikipedia / BBC / Reddit / YouTube）": "Global social browsing trail (Wikipedia / BBC / Reddit / YouTube)",
    "全选": "Select all",
    "全部代理节点": "All proxy nodes",
    "全部任务结果": "All task results",
    "全部分组": "All Groups",
    "全部动作": "All actions",
    "全部处理状态": "All statuses",
    "全部寄样阶段": "All sample stages",
    "全部工单状态": "All ticket statuses",
    "全部已归组": "All grouped",
    "全部店铺已绑定独立固定 IP": "All stores bound to dedicated static IPs",
    "全部情绪 / 意向": "All sentiments / intents",
    "全部标签": "All Tags",
    "全部浏览器窗口": "All browser windows",
    "全部环境": "All profiles",
    "全部立项阶段": "All pipeline stages",
    "全部采集类型": "All scrape types",
    "全部（Cookie + localStorage / IndexedDB）": "All (Cookie + localStorage / IndexedDB)",
    "公司/发布方": "Company / Publisher",
    "公司/站点": "Company / Site",
    "六": "Sat",
    "共 0 个任务": "0 tasks",
    "共 0 家店铺": "0 stores",
    "共 0 条线索": "0 leads",
    "共 0 条结果": "0 results",
    "共 1 个任务": "1 task",
    "共 1 家店铺": "1 store",
    "共 12 个纳管环境": "12 managed profiles",
    "共 6 个分组": "6 groups",
    "共用": "Shared",
    "共用 IP": "Shared IP",
    "关联的浏览器窗口不存在": "Associated browser profile does not exist",
    "关键词": "Keywords",
    "关键词搜客户/达人": "Search leads / creators by keyword",
    "关键词搜索": "Keyword search",
    "关闭书签管理": "Close bookmarks manager",
    "关闭内嵌视口": "Close embedded viewport",
    "关闭同步器": "Close synchronizer",
    "关闭回收站": "Close Trash",
    "关闭多窗口同步": "Close multi-window sync",
    "关闭标签页": "Close tab",
    "关闭正在运行的指纹浏览器窗口并保存便携登录态。": "Close the running anti-detect browser profile and save its portable session state.",
    "关闭此画面": "Close view",
    "关闭此窗口后可修改 User-Agent。": "Close this window to edit the User-Agent.",
    "关闭此窗口后可修改。": "Close this window to edit.",
    "关闭此窗口后可修改像素噪声。": "Close this window to edit pixel noise.",
    "关闭此窗口后可修改指纹设置。": "Close this window to edit fingerprint settings.",
    "关闭此窗口后可修改音频噪声。": "Close this window to edit audio noise.",
    "关闭此窗口后可修改预览设置。": "Close this window to edit preview settings.",
    "关闭此窗口画面": "Close window view",
    "关闭浏览器窗口": "Close browser window",
    "关闭浏览器窗口 ·": "Close browser profile ·",
    "关闭环境": "Close profile",
    "关闭环境详情": "Close profile details",
    "关闭窗口": "Close window",
    "关闭窗口后可修改。": "Close window to edit.",
    "关闭窗口环境": "Close profile environment",
    "关闭窗口设置": "Close window settings",
    "关闭视口 (Esc)": "Close viewport (Esc)",
    "兴趣关键词（选填）": "Interest keywords (optional)",
    "其他": "Other",
    "其他书签": "Other bookmarks",
    "其他站点": "Other sites",
    "养号中": "Warming up",
    "养号中的窗口": "Warming-up windows",
    "养号任务列表": "Warm-up tasks",
    "养号周期（天）": "Warm-up cycle (days)",
    "养号模版": "Warm-up templates",
    "养号模版列表": "Warm-up template list",
    "养号计划不存在": "Warmup plan not found",
    "内存池实时指标": "Live memory pool metrics",
    "内存策略": "Memory policy",
    "内容": "Content",
    "内容不能为空": "Content cannot be empty",
    "内容创作者": "Content Creator",
    "内容标题 / 备注": "Content title / notes",
    "内嵌操控": "Embedded Control",
    "内嵌视口": "Embedded viewport",
    "内置合规审查：严禁出现“改好评返现 / 删差评退款”违规敏感词，防止触发平台操纵评论封店": "Built-in compliance check: blocks prohibited terms like \"cashback for positive reviews\" or \"refund to delete negative reviews\" to prevent review-manipulation bans",
    "写入方式": "Write mode",
    "写入窗口独立记忆 ·": "Write profile memory ·",
    "冲突": "Conflict",
    "冷启动期，前 3~4 天盲目发帖极易触发 0 播限流或封号。请先推进养号，或在阶梯养号页手动解除防呆锁。": "Cold-start phase: posting blindly in the first 3–4 days easily triggers 0-view throttling or account bans. Progress warmup first, or manually unlock the safeguard on the Tiered Warmup page.",
    "冷启动禁发帖": "No Cold-Start Posts",
    "冷启动：": "Cold start:",
    "净变化 +0": "Net change +0",
    "净增粉": "Net followers",
    "准备中…": "Preparing…",
    "凭证不存在": "Credential not found",
    "凭证名称 *": "Credential name *",
    "凭证名称不能为空": "Credential name cannot be empty",
    "凭证已加密保存": "Credential encrypted and saved",
    "凭证已更新": "Credential updated",
    "出单量 · 累计带货 GMV": "Orders · Cumulative affiliate GMV",
    "出口": "Exit",
    "出口 IP 已偏离锁定值 ${esc(w.locked_exit_ip)}，点击解除锁定": "Exit IP drifted from locked ${esc(w.locked_exit_ip)}; click to unlock",
    "出口 IP 已偏离锁定值（原锁定": "Exit IP deviated from locked value (locked",
    "出口 IP 已变动（原锁定": "Exit IP changed (locked",
    "出口 IP 未知，仅禁用非代理 UDP": "Exit IP unknown; only non-proxy UDP disabled",
    "出口 IP 查询失败，可重新检测。": "Exit IP lookup failed. Try re-checking.",
    "出口 IP 漂移时自动拦截启动，点击解锁": "Block launch if exit IP drifts; click to unlock",
    "出口 IP 漂移：当前": "Exit IP drifted: current",
    "出口与锁定的固定 IP": "Exit and locked static IP",
    "出口地区": "Exit region",
    "出口地区/IP": "Exit region/IP",
    "出口通信正常（当前通道未返回运营商 ASN）": "Exit traffic OK (carrier ASN not returned by channel)",
    "分发正常": "Distribution OK",
    "分块请求体不完整": "Incomplete chunked request body",
    "分块请求体提前关闭": "Chunked request body closed prematurely",
    "分组不存在": "Group not found",
    "分组已创建": "Group created",
    "分组总数": "Total groups",
    "分组统计概览": "Group stats overview",
    "分组：已删除": "Group: Deleted",
    "分配代理": "Assign proxy",
    "分配挂载窗口": "Assign attached windows",
    "分配窗口": "Assign Profile",
    "切换业务工作台": "Switch workspace",
    "切换业务工作台与设置默认展示": "Switch workspace & default view",
    "切换代理为直连模式": "Switch proxy to direct mode",
    "切换宽屏模式": "Toggle wide mode",
    "切换平台账号密码": "Switch platform credentials",
    "切换月份": "Switch month",
    "切换服务商不会覆盖其他厂商已存密钥，亦支持填写中转或本地 Ollama 地址": "Switching providers won't overwrite saved keys for other vendors; relay or local Ollama URLs are also supported",
    "列表内容": "List items",
    "列表条数": "Item count",
    "刚刚": "Just now",
    "刚活跃": "Just active",
    "创作者发布页（": "Creator publish page (",
    "创作者页面并": "Creator page and",
    "创建、打开或修改环境后，这里会记录操作。": "Actions are logged here when profiles are created, opened, or modified.",
    "创建后立即开始抓取": "Start scraping immediately after creation",
    "创建定时任务": "Create scheduled task",
    "创建店铺窗口": "Create store window",
    "创建店铺窗口后，可在此查看各店已存 Cookie 数量与卖家后台书签": "Create store profiles to view saved cookie counts and Seller Central bookmarks here",
    "创建成功": "Created",
    "创建方式": "Creation method",
    "创建环境": "Create profile",
    "创建空白自定义窗口": "Create blank custom window",
    "删差评": "Remove negative reviews",
    "删除": "Delete",
    "删除中…": "Deleting…",
    "删除中断，请重试永久删除。": "Deletion interrupted. Please retry permanent delete.",
    "删除书签": "Delete bookmark",
    "删除代理": "Delete proxy",
    "删除任务": "Delete task",
    "删除保险箱凭证": "Delete vault credential",
    "删除凭证": "Delete credential",
    "删除分组": "Delete group",
    "删除失败，请重试": "Delete failed, please try again",
    "删除定时任务": "Delete scheduled task",
    "删除对话": "Delete conversation",
    "删除扩展": "Remove extension",
    "删除模版": "Delete template",
    "删除此条记录": "Delete this record",
    "删除环境": "Delete profile",
    "删除记录": "Delete record",
    "删除该环境的全部 Cookie？下次打开需要重新登录。": "Delete all Cookies for this profile? You'll need to sign in again next time.",
    "利润过薄慎入": "Thin margin — proceed with caution",
    "刷新代理列表": "Refresh proxy list",
    "刷新任务列表": "Refresh task list",
    "刷新凭证列表": "Refresh credential list",
    "刷新函件": "Refresh letters",
    "刷新店铺列表": "Refresh store list",
    "刷新当前窗口画面": "Refresh current window view",
    "刷新数据": "Refresh data",
    "刷新测算": "Recalculate",
    "刷新画面": "Refresh view",
    "刷新结果": "Refresh results",
    "刷新页面": "Reload page",
    "前几天禁发帖": "No-post initial days",
    "前台商品链接（可选）": "Storefront product URL (optional)",
    "前台目标售价 ($)": "Target listing price ($)",
    "前序工具调用已中断或跳过": "Previous tool call was interrupted or skipped",
    "前往网址": "Go to URL",
    "前往设置配置": "Go to Settings",
    "副本": "Copy",
    "加入监控池": "Add to watchlist",
    "加入防跟卖盯防": "Add to hijack monitor",
    "加载 AI 防封窗口失败：": "Failed to load AI anti-ban window:",
    "加载保险箱失败": "Failed to load vault",
    "动作与定制内容": "Actions & custom content",
    "动作流": "Action flow",
    "勾选未分组": "Select ungrouped",
    "勾选本次要操作的浏览器窗口": "Select browser windows for this action",
    "勾选生效分组（可多选）": "Select active groups (multi-select)",
    "勾选目标": "Select targets",
    "勾选目标浏览器窗口（可多选）": "Select target browser windows (multi-select)",
    "勾选需要自动挂载该扩展的浏览器窗口（不会覆盖窗口已有的其他扩展）": "Select windows to auto-load this extension (won't overwrite existing extensions)",
    "包含环境登录态（Cookie / LocalStorage / IndexedDB）": "Include session state (Cookie / LocalStorage / IndexedDB)",
    "包材/仓租/质检杂费 ($)": "Packaging / storage / QC fees ($)",
    "北美桌面人体工学与拓展坞品牌旗舰店 (prime_gear_us)。严格遵守店铺防关联合规操作，修改 Listing 价格或库存前必须人工二次核验。": "North America desktop ergonomics & docking station flagship store (prime_gear_us). Strictly follow anti-association store compliance; manual double-check is required before modifying Listing price or inventory.",
    "北美桌面美学与效率好物种草博主 (@glow_studio_us)。文案简短自然、口语化美式英文，首句直给痛点或爽点，结尾带 #desksetup #creatorworkflow，严禁硬广腔。": "North America desk setup & productivity creator (@glow_studio_us). Keep copy short, natural, and conversational in American English, lead with the pain point or hook, end with #desksetup #creatorworkflow, and avoid hard-sell tone.",
    "北美电商消费池（NYTimes / Amazon / eBay / BestBuy）": "North America shopping pool (NYTimes / Amazon / eBay / BestBuy)",
    "北美跨境电商轨迹（NYTimes / Amazon / eBay / BestBuy）": "North America cross-border trail (NYTimes / Amazon / eBay / BestBuy)",
    "匹配方式": "Match mode",
    "午后好，风正顺，宜远行": "Good afternoon — smooth sailing ahead",
    "半托管供货核价模型，重点核算海外仓尾程与活动报名折让": "Semi-managed supply pricing model, focusing on overseas warehouse last-mile delivery and campaign discounts",
    "半托管核价模型：本土仓尾程 + 活动促销预留": "Semi-managed pricing: local warehouse last-mile + promo reserve",
    "协议": "Protocol",
    "协议必须是 HTTP、HTTPS 或 SOCKS5": "Protocol must be HTTP, HTTPS, or SOCKS5",
    "协议必须是 http/https/socks5": "Protocol must be http/https/socks5",
    "单个素材文件不能超过 512MB": "Single media file cannot exceed 512MB",
    "单件净利 · 净利率": "Net profit/unit · Net margin",
    "单件头程海运/空派 (¥ RMB)": "First-mile sea/air freight per unit (¥ RMB)",
    "单品亏损预警": "SKU loss alert",
    "单品成本与平台费率参数": "Unit cost & platform fee parameters",
    "单次": "Once",
    "单次定时": "One-time schedule",
    "单次执行完自动休眠释放内存": "Auto-sleep after single run to free memory",
    "单次执行日期时间": "One-time run date & time",
    "单次时长（分钟）": "Duration per run (min)",
    "单次最多批量排入 60 条素材任务": "Maximum 60 media tasks can be queued per batch",
    "单选": "Single select",
    "单页抓取 ·": "Single-page scrape ·",
    "单页自动下拉滚屏": "Auto-scroll down single page",
    "卖家": "Sellers",
    "卖家后台": "Seller Center",
    "卖家后台登录密码（Fernet 本地加密保存）": "Seller central password (stored locally with Fernet encryption)",
    "卖家后台登录邮箱 / 账号": "Seller central email / username",
    "卖家后台网址（留空自动匹配官方后台并生成书签栏）": "Seller central URL (auto-matches official portal & generates bookmarks if blank)",
    "卖家数 / 跟卖状态": "Sellers / Hijack status",
    "卖家账号 / 2FA": "Seller account / 2FA",
    "卸载扩展": "Uninstall extension",
    "历史对话记录": "Chat history",
    "压缩包是空的": "Archive is empty",
    "压缩包路径非法": "Invalid archive path",
    "原帖 / 会话直达链接（可选）": "Direct post / thread URL (optional)",
    "原生同宿主画像（GPU 着色器、字体度量、默认朗读声音与真机硬件规格一致）": "Native host-aligned fingerprint (GPU shaders, font metrics, and default TTS voice match real hardware specs)",
    "原生同宿主真机规格": "Native host hardware spec",
    "去测试并绑定代理 IP": "Test & bind proxy IP",
    "去绑定代理": "Bind proxy",
    "去跟进": "Follow Up",
    "反检测安全策略禁止调用": "Blocked by anti-detect security policy",
    "发布日期": "Publish date",
    "发布正文与 #标签（可选）": "Caption & #hashtags (optional)",
    "发布正文与 #标签（可选，采用零粘贴仿真敲入）": "Caption & #hashtags (optional, typed without paste)",
    "发布规格": "Publish specs",
    "发帖完成后": "After posting",
    "发生错误": "An error occurred",
    "发送": "Send",
    "发送 (Enter)": "Send (Enter)",
    "取消 (Esc)": "Cancel (Esc)",
    "取消常驻": "Unpin",
    "取消常驻锁定": "Unlock pin",
    "取消重命名": "Cancel rename",
    "受众地区": "Target audience region",
    "变更窗口代理": "Change profile proxy",
    "只同步 Cookie": "Sync Cookie only",
    "只同步 localStorage / IndexedDB": "Sync localStorage / IndexedDB only",
    "只导出配置与指纹，不含 Cookie": "Export config & fingerprint only (no Cookie)",
    "只有打开/关闭支持进度": "Only open/close actions support progress",
    "只读安全": "Read-Only Safe",
    "可在「代理 IP」中添加代理，再绑定到窗口。": "Add proxies in \"Proxy IP\", then bind them to windows.",
    "可多选": "Multi-select",
    "可核对请求头与硬件读数。外部编程智能体（Claude Code、Codex、Cursor）可通过内置 MCP Server 调用全部 57 个无痕操控工具：": "Verify request headers & hardware readings. External coding agents (Claude Code, Codex, Cursor) can call all 57 stealth automation tools via the built-in MCP Server:",
    "可用（含优化建议）": "Available (with tips)",
    "可疑跟卖店铺名（可选，用于警告信）": "Suspected hijacker store name (optional, for warning letter)",
    "可选分组": "Optional group",
    "可选：为该窗口单独定制并逐字拟人输入的文案草稿": "Optional: custom text draft tailored for this profile to type character-by-character",
    "可选：以贝塞尔拟人鼠标曲线点击的元素 CSS 选择器": "Optional: CSS selector of the element to click with a human-like Bezier mouse curve",
    "可选：保存或更新该窗口的标准作业流程 SOP（常用入口 URL、跑通的操作步骤顺序、关键选择器与避坑提示）": "Optional: save or update this profile's SOP (common entry URLs, verified step sequence, key selectors, and pitfalls)",
    "可选：先跳转到该网址": "Optional: navigate to this URL first",
    "可选：惯性滚轮上下滑动像素距离（正数向下）": "Optional: inertia wheel scroll distance in pixels (positive scrolls down)",
    "可选：按下指定键盘按键（如 Enter, Tab, Escape）": "Optional: press a specific key (e.g., Enter, Tab, Escape)",
    "可选：按名称、账号用户名或备注模糊筛选": "Optional: fuzzy filter by name, username, or notes",
    "可选：按社媒平台筛选，如 x, tiktok, instagram, facebook, reddit, youtube": "Optional: filter by social platform, such as x, tiktok, instagram, facebook, reddit, youtube",
    "可选：是否自动填入该窗口托管的账密/2FA": "Optional: whether to autofill managed credentials/2FA for this profile",
    "可选：更新该窗口账号的整体人设/风格定位描述": "Optional: update the overall persona/style positioning description for this profile's account",
    "可选：结构化记忆条目的内容": "Optional: content of the structured memory entry",
    "可选：结构化记忆条目的键名（如 发帖语言、常用标签、内容禁忌）": "Optional: key name of the structured memory entry (e.g., post_language, common_tags, content_taboos)",
    "可选：输入目标框的 CSS 选择器": "Optional: CSS selector of the target input field",
    "可随时开始采集": "Ready to scrape anytime",
    "台北": "Taipei",
    "号池内所有采集窗口均触发频控或验证冷却保护，已暂停等待人工复核": "All scraping profiles in the pool hit rate limits or verification cooldowns; paused pending manual review",
    "各店铺 Cookie 与后台书签": "Store Cookies & seller bookmarks",
    "各店铺代理状态": "Store proxy status",
    "合作": "Collab",
    "合并更新（保留已有，推荐）": "Merge & update (keep existing, recommended)",
    "合并（同名 Cookie 覆盖，其余保留）": "Merge (overwrite same-name Cookie, keep others)",
    "同名视频与文案（如 hook_01.mp4 + hook_01.txt）会自动配对成一条排期；也支持 Claude Code / Codex 通过 MCP 工具 batch_schedule_social_posts 自动批量投递": "Matching video & caption files (e.g. hook_01.mp4 + hook_01.txt) auto-pair into scheduled posts; also supports batch delivery by Claude Code / Codex via MCP tool batch_schedule_social_posts",
    "同平台其他窗口共用此出口 IP": "Shared exit IP with other windows on same platform",
    "同平台多窗口共用此代理：${esc(conflictPlats.join(": "Proxy shared by multiple same-platform windows: ${esc(conflictPlats.join(",
    "同时在后台静默启动多个指纹浏览器环境，并将所有窗口实时画面回传到控制台内嵌监视器。默认保持后台静默不跳前；仅当用户明确要求把外部桌面窗口平铺到屏幕时才传 arrange_layout。": "Silently launch multiple anti-detect browser profiles in the background and stream live views to the console's embedded monitor. Stays silent in the background by default; pass arrange_layout only when the user explicitly asks to tile external desktop windows on screen.",
    "同步 navigator.platform、User-Agent Client Hints 与 platformVersion；Windows 预设会配套字体和语音。社媒/电商建议同系统，跨系统会与 Emoji、字体和语音冲突。": "Syncs navigator.platform, User-Agent Client Hints, and platformVersion; Windows preset matches fonts and speech. Same-OS is recommended for social/e-commerce to avoid Emoji, font, and voice mismatches.",
    "同步打开的网址": "Sync open URLs",
    "同步登录态": "Sync session state",
    "同步窗口凭证": "Sync window credentials",
    "同步网页语言、HTTP 请求头、Intl 区域及默认朗读声音（speechSynthesis），避免语言与默认语音冲突。": "Syncs page language, HTTP headers, Intl locale, and default speechSynthesis voice to avoid language/voice mismatches.",
    "同步范围": "Sync scope",
    "同步项勾选": "Sync items",
    "同行对标账号爆款异动追踪、评论私信情绪识别与 B2B 高意向询盘收件池": "Competitor viral spike tracking, comment/DM sentiment analysis & high-intent B2B inquiry inbox",
    "名称/主机/端口必填": "Name, host, and port are required",
    "名称为空": "Name is empty",
    "名称前缀": "Name prefix",
    "名称或凭据含无效字符": "Name or credentials contain invalid characters",
    "后台启动窗口": "Launch in background",
    "后台浏览器已关闭或连接断开": "Background browser closed or disconnected",
    "后台运行（无头）": "Run in background (headless)",
    "向上": "Up",
    "向下": "Down",
    "向右收起 AI 中控栏 (⌘J)": "Collapse AI sidebar right (⌘J)",
    "向当前焦点输入框直接粘贴文本（支持中文、密码、验证码）": "Paste text into focused input (supports CJK, passwords, OTPs)",
    "向用户展示的选择提示语，如：检测到您有多个社媒账号，请勾选本次要操作的窗口：": "Selection prompt shown to the user, e.g., Multiple social accounts detected. Select the profiles to operate on:",
    "向运行中的卖家登录页自动填入账号、密码与实时 2FA": "Auto-fill username, password, and live 2FA on active seller login page",
    "向运行中的卖家登录页自动填入账号密码": "Auto-fill credentials on active seller login page",
    "向运行中的窗口自动填入账号密码": "Auto-fill credentials in active window",
    "否（显示窗口）": "No (show window)",
    "含 15% 类目佣金 + FBA 尾程派送费 + 12% PPC 广告 TACoS": "Includes 15% referral fee + FBA fulfillment + 12% PPC TACoS",
    "含 15% 类目佣金 + FBA 尾程派送费 + 12% PPC 广告 TACoS 预留": "Includes 15% category referral fee + FBA fulfillment fee + 12% PPC TACoS reserve",
    "含 15% 类目佣金 + WFS 仓配费 + 站内广告预留": "Includes 15% referral fee + WFS fulfillment + on-site ad reserve",
    "含 15% 类目佣金 + WFS 官方仓配费 + Sponsored Search 广告占比": "Includes 15% category referral fee + WFS fulfillment fee + Sponsored Search ad share",
    "含 6% 小店佣金 + FBT 尾程 + 15% 达人佣金 + 3% 投流": "Includes 6% shop fee + FBT fulfillment + 15% creator commission + 3% paid ads",
    "含 6% 平台佣金 + FBT 尾程 + 15% 达人带货佣金 + 3% 投流损耗": "Includes 6% platform commission + FBT fulfillment + 15% affiliate commission + 3% ad spend buffer",
    "含 Markdown 全文": "Full Markdown",
    "含 Stripe/PayPal 费率 + 国际专线运费 + Meta/Google CPA": "Includes Stripe/PayPal fees + cross-border shipping + Meta/Google CPA",
    "含 Stripe/PayPal 通道费 + 云途/燕文专线直发 + Meta/Google 广告 CPA 占比": "Includes Stripe/PayPal gateway fee + YunExpress/Yanwen direct line + Meta/Google CPA ad share",
    "含佣金 + 免运活动服务费 + 站内搜索广告预留": "Includes commission + free-shipping promo fee + search ad reserve",
    "启动与浏览": "Launch & browse",
    "启动失败": "Launch failed",
    "启动已取消": "Launch canceled",
    "启动时按顺序在独立标签页中打开下方填写的网址。": "Open the URLs below sequentially in separate tabs on launch.",
    "启动更新失败": "Failed to start update",
    "启动浏览器窗口": "Launch browser profile",
    "启动浏览器窗口 ·": "Launch browser profile ·",
    "启动窗口": "Launch window",
    "启动绑定的浏览器窗口": "Launch bound browser window",
    "启动网址仅支持最长 1024 字符的 HTTP/HTTPS 网址，且不能包含空白字符。": "Startup URL only supports HTTP/HTTPS URLs up to 1024 characters with no whitespace.",
    "启动网址必须以 http:// 或 https:// 开头并包含有效域名。": "Startup URL must start with http:// or https:// and include a valid domain.",
    "启动网址必须是字符串。": "Startup URL must be a string.",
    "启动超时": "Launch timed out",
    "启动超时（": "Launch timed out (",
    "启动进度": "Launch progress",
    "启用智能内存池": "Enable smart memory pool",
    "启用状态": "Status",
    "告诉 AI 你想提取什么（支持任意网站）": "Tell AI what to extract (works on any site)",
    "周": "Weekly",
    "周一": "Mon",
    "周一至周五": "Mon–Fri",
    "周一至周五 09:00 · 错峰启动": "Mon–Fri 09:00 · Staggered launch",
    "周三": "Wed",
    "周二": "Tue",
    "周五": "Fri",
    "周六": "Sat",
    "周发帖频次": "Weekly post frequency",
    "周四": "Thu",
    "周日": "Sun",
    "周更频次 / 均播": "Weekly posts / Avg views",
    "命中监控词": "Matched keywords",
    "命令或": "Command or",
    "响应超时": "Response timed out",
    "唤醒": "Wake",
    "唤醒自动恢复会话": "Auto-restore session on wake",
    "售价": "Price",
    "售后与达人切换": "Support & creator toggle",
    "售后与达人带货概览": "Support & creator affiliate overview",
    "售后工单不存在": "After-sales ticket not found",
    "售后差评与站内信": "Negative reviews & buyer messages",
    "商品名称": "Product name",
    "商品标题": "Product title",
    "四": "Thu",
    "回收站中没有此环境": "Profile not found in Trash",
    "回收站中的会话记录异常": "Invalid session record in Trash",
    "回收站为空。": "Trash is empty.",
    "回收站环境": "Trashed profiles",
    "回收站环境已更新，请刷新后重试。": "Trash profile was updated; please refresh and retry.",
    "回收站环境记录异常": "Invalid Trash profile record",
    "回收退出会话": "Reclaim exited sessions",
    "固定 IP 匹配": "Fixed IP match",
    "固定 IP 锁": "Static IP lock",
    "固定 IP 锁定": "Static IP lock",
    "固定 IP 防跳变与多号隔离": "Static IP lock & multi-account isolation",
    "固定代理 IP": "Static proxy IP",
    "固定代理 IP 核对": "Pinned Proxy IP Check",
    "固定分钟循环间隔": "Fixed interval (min)",
    "国家 / 语言": "Country / Language",
    "图片": "Images",
    "圣保罗": "São Paulo",
    "在 Moltskin Chromium 无头模式中打开 CreepJS 并截图，运行前需要先关闭环境。": "Open CreepJS in headless Moltskin Chromium and capture a screenshot. Close the profile before running.",
    "在 Moltskin 内嵌大屏直接点击、输入、扫码": "Click, type, and scan QR codes directly in Moltskin's embedded view",
    "在 Moltskin 内嵌视口实时查看并操控（可点击、输入、扫码）": "View and control in real time via Moltskin's embedded viewport (click, type, scan QR)",
    "在 `": "In `",
    "在「网页数据采集」中按网址、按关键词搜索或 AI 提取后，所有结果都会汇总在这里支持导出 Excel 与 Markdown": "Results from URL scraping, keyword search, or AI extraction in Web Scraper appear here for Excel and Markdown export.",
    "在主控窗口内的点击、滚轮、输入与网址跳转会实时同步到所有受控窗口。": "Clicks, scrolling, typing, and navigation in the primary window sync to all controlled windows in real time.",
    "在任意指纹窗口中打开": "Open in any fingerprint window",
    "在后台静默启动单个指定的指纹浏览器环境，并将实时画面回传到控制台内嵌小窗口（保持后台不动，不跳到前台覆盖控制台）。": "Silently launch a single specified anti-detect browser profile in the background and stream its live view to the console's embedded mini-window (stays in the background without popping over the console).",
    "在吗": "Are you there?",
    "在哪个平台搜索": "Search platform",
    "在已打开的浏览器窗口中跳转到指定网址。": "Navigate to the specified URL in an open browser profile.",
    "在当前窗口按下指定键盘按键（如 Enter, Tab, Escape, Backspace）。": "Press a specified key in the active profile window (e.g., Enter, Tab, Escape, Backspace).",
    "在此日期新建排期": "New schedule on this date",
    "在目标窗口中打开，可读取该窗口的 UA、硬件并发数和设备内存。": "Open in the target window to read its UA, hardware concurrency, and device memory.",
    "在目标窗口打开": "Open in target window",
    "在线活跃": "Active",
    "在网址中插入 {1..5} 自动生成第 1 到第 5 页": "Insert {1..5} in the URL to auto-generate pages 1 to 5",
    "地区": "Region",
    "地区一致": "Region match",
    "地区时区 · 延迟": "Region & timezone · Latency",
    "地区未知": "Unknown region",
    "地址": "Address",
    "地理位置经纬度或精度范围无效": "Invalid geolocation coordinates or accuracy range",
    "坏了": "Broken",
    "垂直刷流互动": "Niche feed engagement",
    "基础稳态": "Baseline steady",
    "填入导入": "Paste to import",
    "填写主机与端口后，保存窗口将优先使用上方自定义代理。": "Once host and port are entered, saving the window will prioritize the custom proxy above.",
    "填写密码时也需要用户名": "Username is required when a password is provided",
    "填写表单": "Fill form",
    "备份中回收站环境的信息不一致": "Inconsistent Trash profile metadata in backup",
    "备份中回收站环境的配置无效": "Invalid Trash profile configuration in backup",
    "备份中的回收站会话或扩展记录无效": "Invalid Trash session or extension record in backup",
    "备份中的数据库不可用：": "Database in backup is unavailable:",
    "备份包包含加密文件": "Backup archive contains encrypted files",
    "备份包包含目录穿越路径": "Backup archive contains path traversal entries",
    "备份包包含绝对路径": "Backup archive contains absolute paths",
    "备份包包含非法文件路径": "Backup archive contains illegal file paths",
    "备份包包含非法符号链接": "Backup archive contains illegal symlinks",
    "备份包含加密代理密码，但缺少 proxy.key": "Backup contains encrypted proxy passwords, but proxy.key is missing",
    "备份包含数据库、扩展和全部环境配置；「清理缓存」仅删除已关闭窗口的临时缓存，完整保留 Cookie 与登录态。": "Backup includes the database, extensions, and all profile configs. \"Clear Cache\" removes only temporary caches of closed windows, preserving Cookies and sessions.",
    "备份包文件条目过多": "Too many file entries in backup archive",
    "备份包无法解压：": "Failed to extract backup archive:",
    "备份包缺少 moltskin.db": "Backup archive is missing moltskin.db",
    "备份包解压后超过大小限制": "Extracted backup exceeds size limit",
    "备份已下载": "Backup downloaded",
    "备份文件过大": "Backup file is too large",
    "备注名称": "Label",
    "备注名称（地区标签）": "Label (region tag)",
    "备注名称（如 美国）": "Label (e.g. US)",
    "备注（可选）": "Notes (optional)",
    "复制 IP": "Copy IP",
    "复制 UA": "Copy UA",
    "复制全部邮箱": "Copy all emails",
    "复制建议回复": "Copy Suggested Reply",
    "复制环境": "Duplicate profile",
    "复制警告信全文": "Copy full notice",
    "复制账号": "Copy Account",
    "复制邮箱": "Copy Email",
    "复制邮箱 ${esc(emailVal)}": "Copy email ${esc(emailVal)}",
    "复制验证码": "Copy Code",
    "多个标签用逗号分隔": "Separate multiple tags with commas",
    "多伦多": "Toronto",
    "多号微噪隔离（同机多开防关联）": "Multi-account micro-noise isolation (same-host anti-association)",
    "多小号轮流抓取达人邮箱、客户联系方式与商品评价，抓完自动休眠省内存": "Rotate sub-accounts to scrape creator emails, customer contacts, and reviews, then auto-hibernate to save memory",
    "多少钱": "How much?",
    "多店防撞 IP": "Multi-store IP collision guard",
    "多时段格式错误：": "Invalid time-window format:",
    "多时段自定义网页浏览与签到动作流": "Multi-slot custom browsing and check-in workflows",
    "多窗口并发任务完成（成功": "Multi-window concurrent tasks finished (succeeded ",
    "多窗口并发巡检页面状态（": "Multi-window concurrent page status check (",
    "多窗口并发执行结果（": "Multi-window concurrent execution results (",
    "多窗口并发编排": "Multi-Window Orchestration",
    "多窗口并发编排执行（": "Multi-window concurrent orchestration (",
    "多窗口执行结果": "Multi-window results",
    "多窗口批量启动（": "Multi-window batch launch (",
    "多窗口真并发编排器：同时在多个浏览器窗口后台静默并发执行跳转、自动填表、拟人鼠标点击、差异化文案逐字输入或滚轮浏览（所有目标窗口在同一时刻同步驱动，控制台四宫格可同时看到双鼠/多鼠移动与炫彩边框）。": "True multi-window concurrent orchestrator: silently and simultaneously run navigation, autofill, human-like clicks, per-window varied typing, or scrolling across multiple browser windows in the background (all target windows are driven synchronously in real time, with multi-cursor movement and glowing borders visible in the 2x2 console grid).",
    "多窗口错峰间隔（秒）": "Stagger interval (sec)",
    "多窗口页面快照": "Multi-window snapshots",
    "多窗口页面读取": "Multi-Window Page Reader",
    "夜深了，余下的交给我": "Late night? Leave the rest to me",
    "夜间智能休眠省内存": "Smart night hibernation",
    "夜间自动保存所有打开标签页与登录 Cookie 换出至磁盘，将驻留内存释放归零": "Automatically saves open tabs and login Cookies to disk overnight, freeing all resident memory",
    "夜间自动保存标签并休眠释放内存": "Auto-save tabs and hibernate overnight to free memory",
    "大类 BSR 排名 / 星级评分": "Category BSR / Star rating",
    "天禁发帖保护": "-day posting cooldown",
    "太贵": "Too expensive",
    "失败": "Failed",
    "失败：": "Failed: ",
    "套用定制": "Apply custom",
    "如 button.checkin": "e.g. button.checkin",
    "如 desk setup, homelab（留空则浏览推荐流）": "e.g. desk setup, homelab (leave blank for For You feed)",
    "如 input[name=q]": "e.g. input[name=q]",
    "如 isp.decodo.com": "e.g. isp.decodo.com",
    "如 美国 · 48.45.79.140": "e.g. US · 48.45.79.140",
    "媒体": "Media",
    "子链接": "Sublinks",
    "字)": " chars)",
    "字体": "Fonts",
    "字体不存在": "Font does not exist",
    "字）": " chars)",
    "存储位置已有同名文件或环境目录链接": "A file or profile directory symlink with the same name already exists at the storage path",
    "存储隔离": "Storage isolation",
    "存在阻断项 · 已拦截启动": "Blocker found · Launch blocked",
    "存在风控隐患": "Risk control warning",
    "存截图": "Save screenshot",
    "安全打开店铺": "Open store safely",
    "安全执行模式": "Safe execution mode",
    "安装包 SHA-256 校验不一致，已拦截不完整文件，请重试": "Installer SHA-256 checksum mismatch. Incomplete file blocked; please try again.",
    "安装包已校验通过并为您打开，拖入 Applications 覆盖即可（本地窗口数据与登录态 100% 保留）。": "Installer verified and opened. Drag it into Applications to replace (local profile data and login sessions are 100% preserved).",
    "安装包（": "Installer (",
    "安装扩展": "Install extension",
    "完全一致": "Exact match",
    "官网 / 黄页找邮箱": "Find emails from sites / directories",
    "定位": "Geolocation",
    "定位与语气": "Positioning & Tone",
    "定位精度必须在 0 到 100000 米之间": "Geolocation accuracy must be between 0 and 100000 meters",
    "定位纬度必须在 -90 到 90 之间": "Latitude must be between -90 and 90",
    "定位经度必须在 -180 到 180 之间": "Longitude must be between -180 and 180",
    "定时任务不存在": "Scheduled task not found",
    "定时任务列表": "Scheduled tasks",
    "定时任务已保存": "Scheduled task saved",
    "定时发帖任务队列": "Scheduled post queue",
    "实时": "Live",
    "实时 6 位验证码预览": "Live 6-digit code preview",
    "实时单品单元经济模型 (Unit Economics)": "Live Unit Economics",
    "实时同屏操控中": "Live screen control active",
    "实时投屏中": "Live casting",
    "实时投屏会话未就绪": "Live screencast session not ready",
    "实时投屏连接已关闭": "Live screencast connection closed",
    "实时投屏连接已断开": "Live screencast connection disconnected",
    "实时识别": "Live Detection",
    "实测值": "Measured",
    "审批拦截": "Approval required",
    "审批模式 · 账号与发布均需确认": "Approval mode · Confirm account & publish",
    "审批模式已挂起真实提交动作，请核对下方目标窗口与变更明细": "Approval mode paused the live submission. Review the target window and changes below.",
    "审批模式：操作账号与最终发布前均需人工确认，可在卡片中直接改稿。": "Approval mode: manual confirmation is required before account actions and publishing. Edit drafts directly in the card.",
    "宫格": "Grid",
    "宽屏视图": "Widescreen view",
    "宽带 / 机房": "ISP / Datacenter",
    "宽带 / 机房 IP 识别": "ISP / Datacenter IP Check",
    "寄样商品 SKU · 佣金率": "Sample SKU · Commission",
    "寄样商品名称 / SKU": "Sample product / SKU",
    "密码": "Password",
    "密码保险箱列表": "Password vault",
    "密码已复制到剪贴板": "Password copied to clipboard",
    "密码（Fernet 加密保存）": "Password (Fernet encrypted)",
    "对指定窗口执行 Cookie Robot 自动浏览预热养号。": "Run Cookie Robot on specified profiles to automate browsing and warm up accounts.",
    "对方账号": "Counterparty account",
    "对标竞品监控": "Competitor tracker",
    "对标竞品监控表": "Competitor tracker table",
    "对标账号 / 赛道": "Benchmark account / Niche",
    "对话已删除": "Conversation deleted",
    "对话标题不能为空": "Conversation title cannot be empty",
    "对话记录不存在": "Conversation not found",
    "导入 Chromium 代理需要包含代理的协议、主机和端口": "Importing a Chromium proxy requires protocol, host, and port",
    "导入 Cookie": "Import Cookie",
    "导入 Cookie →": "Import Cookie →",
    "导入 Cookie 免登录": "Import Cookie (skip login)",
    "导入、导出与回收站": "Import, Export & Trash",
    "导入方式": "Import method",
    "导入老店 Cookie": "Import legacy store Cookie",
    "导入预览": "Import preview",
    "导出 CSV": "Export CSV",
    "导出 Excel (CSV)": "Export Excel (CSV)",
    "导出 JSONL": "Export JSONL",
    "导出 Markdown": "Export Markdown",
    "导出全部配置": "Export all configs",
    "导出失败": "Export failed",
    "导出报表": "Export report",
    "导出接口返回错误，无法导入 Cookie": "Export endpoint returned an error; unable to import cookies",
    "导出文件缺少环境列表": "Export file is missing the profile list",
    "导航地址不能为空": "Navigation URL cannot be empty",
    "将为该 Chromium 环境重新生成一套自洽的平台、UA、显卡、屏幕、CPU/内存与噪声画像，Cookie 和登录态保持不变。": "Regenerates a consistent Chromium profile (platform, UA, GPU, screen, CPU/memory, and noise) while keeping Cookies and sessions intact.",
    "将后台浏览器调整为 1280×840 标准宽屏": "Resize background browser to 1280×840 widescreen",
    "将当前打开的多个桌面浏览器窗口一键整齐排列在屏幕上。": "Neatly tile all currently open desktop browser windows across the screen in one click.",
    "将所选平台主页设为自定义启动页": "Set selected platform homepage as custom startup page",
    "尚未启动": "Not started",
    "尚未固化同宿主真机硬件画像": "Host-matched native hardware profile not yet locked",
    "尚未建立持久化登录 Cookie，首次打开将自动填入托管凭证": "No persistent login cookies yet; managed credentials will be autofilled on first launch",
    "尚未执行": "Not run yet",
    "尚未拖入素材": "No media added yet",
    "尚未检测出口 IP": "Exit IP not checked",
    "尚未添加代理节点": "No proxy nodes added",
    "尚未添加对标竞品账号，点击右上角「添加对标竞品」即可盯防同行爆款": "No competitor accounts added yet. Click \"Add Competitor\" in the top right to track winning products.",
    "尚未绑定代理 IP（已禁止直接打开）": "No proxy IP bound (direct launch blocked)",
    "尚未绑定代理 IP（默认禁止本机网络直连打开）": "No proxy IP bound (direct local network launch is blocked by default)",
    "尚未配置": "Not configured",
    "尚未配置自洽指纹画像": "Consistent fingerprint profile not configured",
    "尚未锁定固定出口 IP（建议开启锁定防止 IP 跳变）": "Static exit IP not locked (recommended to prevent IP rotation)",
    "尺幅之内，山海同频": "Within one frame, every horizon in sync",
    "层叠": "Cascade",
    "层叠排列": "Cascade windows",
    "屏幕 / 窗口": "Screen / Window",
    "屏幕尺寸": "Screen Size",
    "展开设置 ▾": "Show settings ▾",
    "岗位/标题": "Role / Title",
    "巡检完成：": "Inspection complete: ",
    "工作日早班按错峰秒数依次唤醒指定分组窗口，避免瞬时并发占满内存与代理带宽": "Staggers weekday morning launches for the selected group by seconds to avoid memory and proxy bandwidth spikes.",
    "工作日早间错峰批量开窗": "Weekday morning staggered launch",
    "工单类型": "Ticket type",
    "差评": "Negative Review",
    "差评/痛点": "Negative reviews / Pain points",
    "差评客诉与达人寄样": "Reviews, tickets & creator samples",
    "差评痛点拆解 ·": "Negative Review Pain Points ·",
    "已上架在售": "Listed & active",
    "已中断": "Interrupted",
    "已从防关联店铺台账移出（原指纹窗口已保留）": "Removed from anti-association store ledger (fingerprint window kept)",
    "已从防封列表移出": "Removed from anti-ban list",
    "已休眠窗口": "Hibernated windows",
    "已保存": "Saved",
    "已保存代理": "Proxy saved",
    "已保存卖家账密与 2FA 配置": "Seller credentials and 2FA saved",
    "已保存标签页与 Cookie 并释放内存，点击打开自动恢复": "Tabs and Cookies saved, memory freed. Click Open to restore.",
    "已保存的环境指纹摘要": "Saved fingerprint summary",
    "已保存采集任务": "Scraping task saved",
    "已保护": "Protected",
    "已保留草稿，未发布": "Draft kept, not published",
    "已停止实时主从同步": "Stopped live window sync",
    "已停止当前任务": "Current task stopped",
    "已关闭「打开前先测 IP」（点打开将直达卖家后台）": "Disabled \"Check IP before launch\" (Open goes directly to seller portal)",
    "已关闭固定 IP 锁": "Static IP lock disabled",
    "已关闭窗口「": "Closed window \"",
    "已关闭防关联保护": "Anti-association guard disabled",
    "已分配时间片启动任务执行…": "Time slice allocated, starting task…",
    "已切换为多号微噪防关联模式": "Switched to multi-account micro-noise mode",
    "已切换为直连模式（跟随本机 IP）": "Switched to direct mode (uses local IP)",
    "已切换为纯净真机稳态（零噪点防降智）": "Switched to clean native-device mode (zero noise)",
    "已删除": "Deleted",
    "已删除凭证": "Credential deleted",
    "已删除排期": "Schedule deleted",
    "已删除自定义养号模版": "Custom warm-up template deleted",
    "已删除采集任务": "Scraping task deleted",
    "已刷新": "Refreshed",
    "已加入对标竞品监控池": "Added to competitor tracker",
    "已加入运营排期月历": "Added to operations calendar",
    "已加入防跟卖与购物车监控": "Added to hijacker & Buy Box monitor",
    "已加密保存卖家密码（留空保持不变）": "Seller password encrypted & saved (leave blank to keep)",
    "已加密保存，留空保持原密码不变": "Encrypted & saved (leave blank to keep current password)",
    "已发片挂车": "Posted with product link",
    "已发视频挂车": "Video posted with product link",
    "已取消": "Canceled",
    "已同步该账号粉丝数": "Follower count synced",
    "已启用 · 仅闲置回收": "Enabled · Idle reclaim only",
    "已启用 · 满额自动腾挪": "Enabled · Auto-evict at limit",
    "已回传窗口实时画面": "Live window screenshot captured",
    "已回复跟进": "Replied & followed up",
    "已在当前组": "In Current Group",
    "已复制": "Copied",
    "已复制 6 位验证码": "6-digit code copied",
    "已复制 MCP 接入命令": "MCP command copied",
    "已复制平台合规售后回复草稿": "Compliant support reply draft copied",
    "已复制建议回复草稿": "Suggested reply draft copied",
    "已复制英文 Cease & Desist 警告信全文": "Full Cease & Desist notice copied",
    "已复制账号": "Account copied",
    "已存 0 条 Cookie · 内置 4 个卖家后台书签": "0 Cookies saved · 4 built-in seller bookmarks",
    "已存 SOP": "Saved SOP",
    "已存卖家密码": "Seller password saved",
    "已存在": "Already exists",
    "已安装扩展": "Installed extensions",
    "已安装的 Chromium 内核": "Installed Chromium engines",
    "已完成": "Completed",
    "已完成仿真人工输入": "Human-like typing completed",
    "已完成养号周期，账号权重稳定可正常发布": "Warmup cycle complete; account trust is stable and ready to post",
    "已完成养号预热（访问": "Warmup complete (visited ",
    "已完成同宿主真机指纹、WebRTC 防泄露与时区对齐加固": "Hardened native fingerprint, WebRTC leak protection, and timezone alignment",
    "已完成指纹与 WebRTC 防泄露加固": "Hardened fingerprint and WebRTC leak protection",
    "已导出": "Exported",
    "已导出 Excel (CSV) 文件": "Exported Excel (CSV) file",
    "已导出 JSONL 文件": "Exported JSONL file",
    "已导出 Markdown 文档": "Exported Markdown document",
    "已导出店铺 Cookie JSON 备份": "Exported store Cookie JSON backup",
    "已导出店铺登录态 Cookie JSON 备份": "Exported store session Cookie JSON backup",
    "已导出社媒运营数据报表 CSV": "Exported social analytics report CSV",
    "已导出防关联店铺台账 CSV": "Exported anti-association store ledger CSV",
    "已就绪": "Ready",
    "已带动出单数": "Attributed orders",
    "已并发就绪": "Concurrently ready",
    "已开启「打开前先测 IP」保护": "Enabled \"Check IP before launch\" guard",
    "已开启「未绑代理禁开」，当前尚未绑定独立代理，已阻止直连启动": "\"Block Launch Without Proxy\" is enabled. No dedicated proxy is bound; direct launch blocked.",
    "已开启冷启动禁发帖": "Cold-start post block enabled",
    "已开启固定 IP 防跳锁（未绑代理或跳 IP 时阻止启动）": "Static IP lock enabled (blocks launch if unbound or IP changes)",
    "已开启实时主从同步并自动宫格对齐窗口": "Live window sync enabled and tiled in grid",
    "已开启新对话": "New conversation started",
    "已开启禁直连保护（未绑代理将拦截启动），点击关闭": "Direct-connect block enabled (blocks launch without proxy); click to disable",
    "已开始网页采集任务（自动轮换小号，抓完休眠释放内存）…": "Web scraping started (auto-rotating sub-accounts, hibernating on finish)…",
    "已开始采集（多窗口自动轮换，抓完自动休眠省内存）…": "Scraping started (auto-rotating windows, hibernating on finish)…",
    "已归档": "Archived",
    "已归组窗口": "Grouped windows",
    "已恢复显示外部桌面窗口": "External desktop windows restored",
    "已截图": "Screenshot saved",
    "已手动停止当前 Agent 任务": "Current agent task manually stopped",
    "已手动停止当前任务": "Current task manually stopped",
    "已打开窗口直接抓": "Scrape open windows",
    "已批准发布": "Approved for publishing",
    "已批准执行": "Approved for execution",
    "已抓 0 条结果 · 查看导出 →": "0 results scraped · View exports →",
    "已折叠": "Collapsed",
    "已拟人点击": "Human-clicked",
    "已拟人逐字输入": "Human-typed",
    "已持久化保存至该窗口独立记忆库": "Saved persistently to this profile's isolated memory",
    "已按": "Pressed ",
    "已按下按键": "Key pressed",
    "已按代理出口对齐时区和语言。": "Timezone and language aligned to proxy exit.",
    "已授权 Solo 高敏发布/提交无人值守权限": "Solo authorized for unattended high-risk publishing & submission",
    "已排期": "Scheduled",
    "已收起外部桌面窗口": "External desktop windows collapsed",
    "已是最新版本": "Up to date",
    "已暂停": "Paused",
    "已暂停等待高敏操作人工审批（可在右侧 AI 中控查看）": "Paused pending manual approval for sensitive action (view in the right AI Control panel)",
    "已暂停自动回收": "Auto-reclaim paused",
    "已更新检测结果": "Check results updated",
    "已更新窗口记忆": "Window memory updated",
    "已有同名窗口，请换一个名称": "A window with this name already exists; choose another",
    "已有旧 SOP：": "Existing SOP: ",
    "已有相同 ID 的活动环境": "An active profile with the same ID already exists",
    "已淘汰": "Dropped",
    "已添加，正在检测…": "Added, checking…",
    "已清空": "Cleared",
    "已清空该店铺沙箱 Cookie": "Store sandbox Cookies cleared",
    "已滑动页面至 Y=": "Scrolled page to Y=",
    "已生成平台合规售后回复草稿并入库": "Compliant support reply draft generated and saved",
    "已生成强密码": "Strong password generated",
    "已登录的站点可能要求重新验证。": "Signed-in sites may require re-verification.",
    "已登记达人寄样履约记录": "Creator sample fulfillment logged",
    "已移入回收站": "Moved to Trash",
    "已移出分组（设为未分组）": "Removed from group (set to Ungrouped)",
    "已移除竞品监控": "Removed from competitor tracker",
    "已移除防跟卖监控条目": "Removed from hijacker monitor",
    "已签收催出片": "Delivered · Nudged for video",
    "已签收催片": "Delivered · Nudged",
    "已经授权的网站也无法读取位置。": "Even authorized sites cannot read your location.",
    "已经授权的网站也无法采集。": "Even authorized sites cannot collect this.",
    "已绑代理环境": "Proxy-bound profiles",
    "已绑定": "Bound",
    "已绑定 2FA 密钥（留空保持不变，可右侧解绑）": "2FA key bound (leave blank to keep, or unbind on the right)",
    "已绑定代理": "Proxy Bound",
    "已绑定账号凭据": "Credentials bound",
    "已绑独立代理": "Dedicated proxy bound",
    "已自动解析代理参数": "Proxy parameters auto-parsed",
    "已解绑 2FA 密钥": "2FA key unbound",
    "已解绑该店铺的 2FA 密钥": "Store 2FA key unbound",
    "已解锁正常发帖": "Posting unlocked",
    "已解除常驻锁定": "Unpinned",
    "已设": "Set",
    "已设为常驻锁定（豁免自动休眠换出）": "Pinned (exempt from auto-suspend)",
    "已设记忆": "Memory Set",
    "已识别代理信息": "Proxy details detected",
    "已识别并填入代理表单": "Proxy details detected and filled",
    "已读取": "Loaded",
    "已读取记忆（人设": "Memory loaded (Persona",
    "已读取页面快照（": "Page snapshot loaded (",
    "已跟进": "Followed up",
    "已跳过": "Skipped",
    "已转跟进": "Followed Up",
    "已载入 Amazon FBA 标准佣金模型": "Standard Amazon FBA fee model loaded",
    "已达到并发上限（": "Concurrency limit reached (",
    "已进入": "Entered",
    "已选": "Selected",
    "已选 0 个窗口": "0 windows selected",
    "已选中文本，可手动复制。": "Text selected. Copy manually.",
    "已选代理不在代理库中": "Selected proxy is not in library",
    "已配置 2FA 动态验证，可在列表或窗口起始页一键获取验证码。": "2FA configured. Get one-click codes from the list or start page.",
    "已配置 2FA，留空保持不变": "2FA configured (leave blank to keep)",
    "已重命名": "Renamed",
    "已重新生成自洽指纹画像": "Consistent fingerprint profile regenerated",
    "已锁固定 IP": "Static IP locked",
    "已锁定固定出口 IP": "Static exit IP locked",
    "已锁定固定出口 IP ${esc(st.bound_exit_ip || st.proxy_exit_ip ||": "Static exit IP locked ${esc(st.bound_exit_ip || st.proxy_exit_ip ||",
    "已锁定固定出口 IP ，点击解除": "Static exit IP locked — click to unlock",
    "已闭环解决": "Resolved",
    "已阻止跳转：当前代理 IP 未连通或与店铺锁定的固定 IP 不一致，请先关闭窗口检查代理，切勿直接登录卖家后台！": "Navigation blocked: proxy IP is disconnected or doesn't match the store's locked static IP. Close the window and check your proxy before signing in to Seller Center!",
    "巴黎": "Paris",
    "布局：": "Layout: ",
    "帖子标题": "Post title",
    "带货平台": "Affiliate platform",
    "带货达人 · 平台": "Affiliate creators · Platform",
    "常规提及": "General mention",
    "常规窗口操作": "Standard Window Actions",
    "常驻": "Pin",
    "常驻与操控中豁免": "Exempt when pinned or active",
    "常驻版块": "Pinned Section",
    "常驻锁定": "Pinned Lock",
    "常驻锁定（豁免自动换出）": "Pin (exempt from auto-swap)",
    "平台": "Platform",
    "平台 · 买家侦察号": "Platform · Buyer scout account",
    "平台合规红线拦截：回复草稿包含疑似诱导改评/删差评敏感词（": "Platform compliance block: Reply draft contains restricted terms suggesting review modification/deletion (",
    "平台类目佣金率 (%)": "Category referral fee (%)",
    "平台绩效通知 / POA 申诉": "Performance notice / POA appeal",
    "平替": "Alternative",
    "平稳": "Steady",
    "并发槽位 3": "Concurrency slots: 3",
    "并发读取各窗口当前页面的正文、URL、标题与可选截图。每批最多": "Concurrently read current page text, URL, title, and optional screenshot across profiles. Max per batch: ",
    "并发跳转 / 自动填表 / 逐窗口差异化拟人输入": "Concurrent navigation / autofill / per-window varied human typing",
    "并拟人滚动停留，前": "with human-like scrolling and dwell; first ",
    "并拟人滚动停留，日常活跃保号": "with human-like scrolling and dwell for daily account maintenance",
    "并排": "Side by side",
    "广告 TACoS / 达人佣金 (%)": "Ad TACoS / Creator commission (%)",
    "广告保本 ROAS / 最高 CPA": "Break-even ROAS / Max CPA",
    "库存 / 差评预警": "Stock / Bad Review Alert",
    "店": "Store",
    "店铺": "Store",
    "店铺代理 IP 检测报告": "Store Proxy IP Check Report",
    "店铺名称（选填，留空按平台与站点命名）": "Store name (optional; defaults to platform & region)",
    "店铺浏览器窗口不存在": "Store browser window not found",
    "店铺环境不存在": "Store profile not found",
    "店铺窗口 / 站点": "Store window / Region",
    "店铺记录不存在": "Store record not found",
    "店铺防关联状态概览": "Store anti-association overview",
    "延迟偏高": "High latency",
    "建联洽谈中": "In outreach",
    "建议": "Suggestion",
    "建议回复草稿：": "Suggested Reply Draft:",
    "建议开启 WebRTC 跟随代理 (proxy) 强化防泄漏": "Recommend enabling WebRTC proxy mode to strengthen leak protection",
    "建议绑定美/日/新/英独立代理": "Recommend binding a dedicated US/JP/SG/UK proxy",
    "开发者社区值班管理员 (moltskin_mod)。负责版本更新公告、问题归档与新手引导，语气友好简洁。": "Developer community moderator (moltskin_mod). Handles release announcements, issue triage, and onboarding in a friendly, concise tone.",
    "开启": "Enable",
    "开启「启动时打开本地页面」后，有头 Chromium 的首个标签页显示当前环境的工作台。关闭该设置或无头运行时打开空白页。": "When \"Open local page on launch\" is enabled, headed Chromium opens this profile's workspace in its first tab. Otherwise or in headless mode, it opens a blank page.",
    "开启保护": "Enable Protection",
    "开启同步器需要指定 1 个主控窗口和至少 1 个被控窗口": "Starting the synchronizer requires 1 master window and at least 1 controlled window",
    "开启后点「打开」，浏览器会先显示本地 IP 检测页，确认代理正常再点进亚马逊 / TikTok 后台，防止代理掉线暴露本机 IP：": "When enabled, clicking \"Open\" shows a local IP check page first so you can verify your proxy before opening Amazon or TikTok Seller Center, preventing local IP leaks:",
    "开启后，Canvas 和 WebGL 读回的部分像素会有 ±1 的色值变化。精确取色、逐像素比对或无损复制时，请关闭此项。": "Adds ±1 color noise to sampled Canvas and WebGL pixel readbacks. Disable for exact color picking, pixel diffing, or lossless copying.",
    "开启后，OfflineAudioContext 渲染结果和解码音频会带稳定的微小样本扰动，听感不变。": "Adds consistent, imperceptible sample-level noise to OfflineAudioContext renders and decoded audio.",
    "开启固定 IP 防关联保护（未绑代理禁开、防止多店撞 IP、IP 变动自动拦截）": "Enable static IP anti-association protection (blocks launch without a proxy, prevents IP collisions across stores, and blocks IP changes)",
    "开启固定出口 IP 防跳锁（未绑代理或出口变动时拦截启动）": "Lock static exit IP (blocks launch if unbound or exit IP changes)",
    "开启多窗口同步": "Enable multi-window sync",
    "开启新对话": "New chat",
    "开始养号": "Start warm-up",
    "开始抓取": "Start scraping",
    "开始测试代理 IP": "Test proxy IP",
    "开始采集": "Start collection",
    "开店前代理 IP 安全检测": "Pre-Store Proxy IP Security Check",
    "开店前代理 IP 安全起始页 · 检测通过再进卖家后台": "Pre-login proxy IP check · Verify before opening Seller Center",
    "开源底层基础设施与浏览器安全团队官号 (@moltskin_dev)。行文克制硬核、多用真实工程指标与架构对比，英文推文控制在 220 字符内，不滥用表情符号。": "Official account of the open-source core infrastructure and browser security team (@moltskin_dev). Restrained, deeply technical tone using real engineering metrics and architecture comparisons; keep English posts under 220 characters and avoid overusing emojis.",
    "开窗与拟稿自动执行，仅在最终发布前确认": "Launches windows and drafts automatically; confirms only before publishing",
    "引用指定浏览器窗口": "Reference browser window",
    "引用窗口至当前对话": "Reference Profile in Chat",
    "张截图": " screenshots",
    "强制 WebRTC 仅走代理阻断真实/局域网 IP 泄露，配合固定住宅 IP 防跳锁与原生真机硬件画像": "Force WebRTC through proxy only to block real/LAN IP leaks, paired with static residential IP jump-lock and native hardware profiles",
    "归属店铺窗口（可选）": "Store window (optional)",
    "归属跟进窗口（可选）": "Follow-up window (optional)",
    "归档": "Archive",
    "当前": "Current",
    "当前 2FA 验证码：": "Current 2FA code: ",
    "当前 BuyBox 购物车价 ($)": "Current BuyBox price ($)",
    "当前代理出口 IP": "Current proxy exit IP",
    "当前任务包含点击/输入步骤，请开启「页面点击与拟人输入」权限": "Current task includes click/input steps; please enable \"Page Click & Human Input\" permission",
    "当前任务未开启「网页访问与内容读取」权限": "\"Web Access & Content Reading\" permission is not enabled for the current task",
    "当前使用系统网络（": "Using system network (",
    "当前使用跨系统模拟指纹（易触发 Turnstile / Sentinel 降智）": "Using cross-OS spoofed fingerprint (prone to Turnstile / Sentinel challenges)",
    "当前内嵌操控环境": "Active embedded profile",
    "当前内核不支持 IPv6 WebRTC 中继保护，请更新内核": "Current kernel does not support IPv6 WebRTC relay protection; please update kernel",
    "当前内核不支持像素噪声，请更新内核后使用。": "Current browser core doesn't support pixel noise. Update the core to use this feature.",
    "当前内核不支持音频噪声，请更新内核后使用。": "Current browser core doesn't support audio noise. Update the core to use this feature.",
    "当前内核无法使用已选代理，请重新选择网络。": "Current browser core can't use the selected proxy. Choose another network.",
    "当前内核缺少 moltskin-audio-noise 补丁，请更新内核以使用音频噪声": "Current kernel lacks the moltskin-audio-noise patch; update kernel to use audio noise",
    "当前内核缺少 moltskin-canvas-noise 补丁，请更新内核以使用像素噪声": "Current kernel lacks the moltskin-canvas-noise patch; update kernel to use canvas pixel noise",
    "当前内核缺少 moltskin-hardware-profile 补丁，请更新内核以配置硬件参数": "Current kernel lacks the moltskin-hardware-profile patch; update kernel to configure hardware specs",
    "当前内核缺少 moltskin-platform 补丁，请更新内核以使用平台预设": "Current kernel lacks the moltskin-platform patch; update kernel to use platform presets",
    "当前内核缺少 moltskin-screen-metrics 补丁，请更新内核以使用屏幕预设": "Current kernel lacks the moltskin-screen-metrics patch; update kernel to use screen presets",
    "当前内核缺少 moltskin-webgl-info 补丁，请更新内核以使用显卡预设": "Current kernel lacks the moltskin-webgl-info patch; update kernel to use WebGL GPU presets",
    "当前出口 IP": "Current exit IP",
    "当前出口（": "Current exit (",
    "当前履约阶段": "Fulfillment stage",
    "当前工具批次已中断": "Current tool batch interrupted",
    "当前已是最新版本，无需更新": "Already up to date; no update needed",
    "当前无同平台撞 IP（可在行内开启「锁定 IP」防止节点意外切换）": "No same-platform IP collision (enable \"Lock IP\" inline to prevent accidental node switching)",
    "当前无驻留浏览器进程": "No background browser processes running",
    "当前暂无纳管的跨境店铺": "No managed cross-border stores yet",
    "当前暂无采集结果": "No results collected yet",
    "当前服务只提供配置记录。更新并重启本机服务后，启动环境即可采样。": "This service version only stores config records. Update and restart the local service, then launch the profile to sample.",
    "当前服务未提供区域设置选项。": "Locale options aren't available in this service version.",
    "当前服务未提供已安装版本列表。": "Installed versions list isn't available in this service version.",
    "当前服务版本未提供 UA 编辑，请更新后使用。": "UA editing isn't available in this service version. Please update.",
    "当前服务版本未提供本地预览。": "Local preview isn't available in this service version.",
    "当前标签页未检测到可见的账号/密码/2FA 输入框": "No visible username, password, or 2FA fields detected on this tab",
    "当前没有可换出的闲置窗口（常驻或操控中窗口已自动豁免）": "No idle windows available to swap out (pinned and active windows are exempt)",
    "当前没有可用于采集的小号窗口，请先创建一个普通浏览窗口": "No burner profile available for scraping; please create a standard browser profile first",
    "当前没有正在运行的桌面浏览器窗口可排列": "No running desktop browser windows to arrange",
    "当前没有正在运行的桌面窗口": "No running desktop windows",
    "当前没有运行中的窗口（请先打开至少 2 个窗口）": "No running profiles (open at least 2 profiles first)",
    "当前浏览器内核未启用系统语音识别，且已配置的模型接口不支持 Whisper 语音转写": "System speech recognition is disabled in this browser kernel, and the configured model endpoint does not support Whisper transcription",
    "当前浏览器实测页": "Live browser test page",
    "当前浏览器环境不支持麦克风录音": "Microphone recording isn't supported in this browser environment",
    "当前浏览器窗口没有打开的网页标签页": "No open web tabs in the current browser window",
    "当前焦点输入框": "Currently focused input",
    "当前环境对应数据会被源环境覆盖，操作不可撤销。": "Current profile data will be overwritten by the source profile. This cannot be undone.",
    "当前环境未开启或尚未就绪本地调试通道，请确认此 Chromium 环境正在运行": "Local debugging channel is not enabled or ready for this profile; confirm the Chromium instance is running",
    "当前窗口": "Current window",
    "当前窗口出口网络与定位": "Current Profile Exit Network & Geo",
    "当前粉丝数": "Followers",
    "当前结果中还没有提取到邮箱地址": "No email addresses extracted yet",
    "当前跟卖卖家总数（>1 自动触发告警）": "Other sellers on listing (alerts if >1)",
    "当前运行版本已是最新发行版；所有窗口指纹、Cookie 登录态与代理数据均独立存储于本地数据目录。": "You're on the latest release. All window fingerprints, cookies, and proxy data are stored locally in isolated directories.",
    "当前还没有创建浏览器窗口": "No browser windows yet",
    "当前还没有定时调度计划": "No schedules yet",
    "当前进度": "Progress",
    "当前选择的内核不支持此限制，可使用标准设置。": "Selected browser core doesn't support this limit; standard settings apply.",
    "当前配置还没有实测记录。启动环境后，刷新结果即可查看。": "No test records for this config yet. Launch the profile and refresh to view.",
    "当前页面未检测到登录输入框": "No login fields detected on this page",
    "当前页面正在显示人机验证，已自动停下": "CAPTCHA detected on page — paused automatically",
    "当匹配到多个候选账号无法唯一确定，或者需要让用户在界面卡片上直观勾选要操作的一个或多个窗口时，调用此工具向用户弹出「可勾选账号选择卡片」。": "Call this tool to display an interactive Account Selection Card when multiple candidate accounts match without a unique result, or when the user needs to visually select one or more profiles to operate on.",
    "当地时间": "Local Time",
    "录入买家站内信 / 中差评合规工单": "Log buyer message / negative review ticket",
    "录入客诉/差评": "Log complaint / negative review",
    "录入监听线索": "Log monitored lead",
    "录入社媒评论 / 询盘监听线索": "Log social comment / inquiry lead",
    "录音数据解码失败": "Failed to decode audio recording",
    "录音时间太短，请按住或点击麦克风说话后再停止": "Recording too short; hold or click the mic, speak, then stop",
    "待后台启动": "Queued to launch",
    "待填写名称": "Untitled",
    "待处理 (SLA)": "Pending (SLA)",
    "待审批": "Pending approval",
    "待开始": "Not started",
    "待归类": "Uncategorized",
    "待排入队列明细": "Pending queue items",
    "待检": "Pending check",
    "待检测": "Unchecked",
    "待确认发布": "Ready to publish",
    "待设密码": "Password Unset",
    "待识别": "Unrecognized",
    "待识别网络": "Unidentified Network",
    "待识别网络类型": "Unidentified Network Type",
    "待跟进": "To follow up",
    "待输入文案": "Copy needed",
    "循环间隔": "Repeat interval",
    "循环间隔（分钟）": "Repeat interval (min)",
    "微噪隔离（多号防关联）": "Micro-Noise Isolation (Anti-Link)",
    "德语": "German",
    "快捷场景": "Quick presets",
    "快捷定制场景模板": "Custom preset templates",
    "快捷导航": "Quick Links",
    "快捷平台模板": "Platform presets",
    "快速新建：${esc(sc.defaultName)}": "Quick create: ${esc(sc.defaultName)}",
    "快速新建：AI 自定义提取任务": "Quick create: AI custom extraction",
    "快速新建：Google 关键词搜索获客": "Quick create: Google keyword lead search",
    "快速新建：企业官网与目录深挖联系方式": "Quick create: Website & directory contact finder",
    "快速新建：电商商品价格与差评采集": "Quick create: Product price & review scraper",
    "快速新建：社媒达人合作邮箱采集": "Quick create: Creator outreach email finder",
    "快速新建：行业文章转存 Markdown": "Quick create: Save articles as Markdown",
    "怎么买": "How to buy",
    "思考过程": "Thinking",
    "恢复": "Restore",
    "恢复中…": "Restoring...",
    "恢复失败": "Restore failed",
    "恢复显示外部桌面窗口": "Restore external desktop window",
    "悉尼": "Sydney",
    "您好": "Hello",
    "您好，需要我做什么": "Hello, how can I help?",
    "惯性滚轮浏览页面 ·": "Inertial scroll browsing ·",
    "成功": "Success",
    "我方价 vs 购物车价": "Our price vs. BuyBox",
    "我方标准售价 ($)": "Our standard price ($)",
    "我方注册商标品牌名（修改后自动更新函件）": "Registered trademark name (auto-updates letters)",
    "或新建分组": "Or create new group",
    "或直接新建分组并移入": "Or create group & move here",
    "或粘贴 Cookie 内容": "Or paste Cookie data",
    "或粘贴新买的代理连接串（支持 host:port:user:pass / socks5:// / curl）": "Or paste a new proxy string (host:port:user:pass / socks5:// / curl)",
    "截取目标浏览器窗口的实时画面回传给用户查看。": "Capture and return a live screenshot of the target browser window for user inspection.",
    "截取窗口画面失败，请确认窗口仍在运行": "Failed to capture window screenshot; confirm the window is still running",
    "截图不存在": "Screenshot not found",
    "截图文件不存在": "Screenshot file not found",
    "截图读取失败": "Failed to load screenshot",
    "所属分组": "Group",
    "所属垂直赛道": "Vertical / Niche",
    "所属平台": "Platform",
    "所属站点": "Site",
    "所有浏览器环境指纹、Cookie 登录态、代理 IP 与加密密钥均独立保存在本地数据目录，升级版本不会删除或重置任何数据。": "All browser fingerprints, cookies, proxy IPs, and encryption keys are stored locally in isolated directories. Updating will never delete or reset your data.",
    "所选代理不存在": "Selected proxy not found",
    "所选分组不存在": "Selected group not found",
    "所选浏览器窗口不存在": "Selected browser window not found",
    "手动": "Manual",
    "手动指定使用哪些小号窗口（不勾选则自动轮换非店铺小号）": "Select alt windows manually (auto-rotates non-store alts if unchecked)",
    "手动设置的时区与代理出口不一致": "Manual timezone does not match proxy exit location",
    "打包中…": "Packaging…",
    "打开前先测 IP": "Check IP before opening",
    "打开平台登录页 ↗": "Open Login Page ↗",
    "打开店铺": "Open store",
    "打开店铺前先显示「代理 IP 检测页」（确认 IP 正常再进卖家后台）": "Show proxy IP check page before opening store (verify IP before Seller Center)",
    "打开店铺窗口前先显示本地代理 IP 检测页": "Show local proxy IP check page before opening store window",
    "打开归属窗口跟进": "Open Profile to Follow Up",
    "打开当前窗口的主页与通知页，检查是否有未读私信、客户评论或异常安全提示，并用简短要点总结。": "Open this window's home and notifications pages, check for unread DMs, customer comments, or security alerts, and summarize in brief bullet points.",
    "打开次数": "Opens",
    "打开环境": "Open profile",
    "打开窗口": "Open window",
    "打开网页": "Open URL",
    "打开网页 ·": "Open URL ·",
    "打开页面": "Open Page",
    "执行 Cookie Robot 养号 (": "Running Cookie Robot warmup (",
    "执行一次": "Run Once",
    "执行中…": "Running…",
    "执行定时任务": "Run scheduled task",
    "执行异常": "Execution error",
    "执行异常：": "Execution error: ",
    "执行权限": "Permissions",
    "执行设置：自动分配非店铺小号轮换 · 自动滚屏 2 次 · 抓完休眠省内存": "Run settings: auto-rotate non-store alts · auto-scroll 2x · suspend on finish",
    "扩展": "Extensions",
    "扩展 manifest.json 格式无效": "Invalid extension manifest.json format",
    "扩展不存在": "Extension not found",
    "扩展仓库概览": "Extensions Overview",
    "扩展压缩包文件条目过多": "Extension archive contains too many file entries",
    "扩展已更新，重启窗口后生效": "Extension updated — restart window to apply",
    "扩展文件超过 40MB": "Extension file exceeds 40MB",
    "扩展目录不存在或缺少 manifest.json": "Extension directory does not exist or is missing manifest.json",
    "扩展目录路径包含 Chromium 不支持的分隔字符": "Extension directory path contains separator characters unsupported by Chromium",
    "扩展解压后超过大小限制": "Extracted extension exceeds size limit",
    "批发": "Wholesale",
    "批量修改环境": "Batch edit profiles",
    "批量关闭": "Batch close",
    "批量关闭浏览器窗口": "Batch close windows",
    "批量创建": "Batch create",
    "批量创建窗口": "Batch create windows",
    "批量后台启动": "Batch Background Launch",
    "批量启动": "Batch Launch",
    "批量启动并排列": "Batch Launch & Tile",
    "批量启动窗口": "Batch Launch Windows",
    "批量导入 TXT / CSV": "Batch import TXT / CSV",
    "批量导入书签内容": "Batch import bookmarks",
    "批量导入书签（支持浏览器导出的 bookmarks.html 或「名称 | 网址」每行一条）": "Batch import bookmarks (supports bookmarks.html or \"Name | URL\" per line)",
    "批量打开": "Batch open",
    "批量打开浏览器窗口": "Batch open windows",
    "批量拖入素材": "Batch drop media",
    "批量拖入视频 / 图文自动定时发帖": "Drop videos or images to auto-schedule posts",
    "批量拖入视频图片与同名文案": "Drop videos, images, and matching copy files",
    "批量操作": "Batch actions",
    "找到": "Found",
    "把另一个同内核环境的 Cookie、LocalStorage、IndexedDB 覆盖到当前环境（两个环境都要先关闭）。": "Overwrite this profile's Cookies, LocalStorage, and IndexedDB with another same-core profile (close both first).",
    "把旧电脑、VPS 或其他浏览器里已登录的店铺 Cookie 导入进来，打开直接延续登录状态，免输密码": "Import logged-in store cookies from another browser, PC, or VPS to stay signed in without re-entering passwords",
    "抓取进度": "Scrape progress",
    "抓完休眠省内存": "Suspend after scraping",
    "抓完后窗口处理": "After scraping",
    "抓完自动休眠省内存": "Auto-suspend after scraping",
    "抓目录子链接": "Crawl sub-links",
    "投诉": "Complaint",
    "报价": "Quote",
    "拉出右侧 AI 中控，可为每个窗口单独保存账号人设，并用一句话同时指挥多个窗口写不重样草稿。也可以在顶栏打开「同步器」将主控窗口操作镜像至被控窗口，或运行自动养号积累浏览记录。": "Open the right-hand AI Hub to save per-window personas and prompt multiple windows to draft unique content at once. You can also launch Sync from the top bar to mirror actions across windows, or run auto warm-up to build browsing history.",
    "拖入或选择本地视频图片与文案文件": "Drop or choose local video, image, and copy files",
    "拖动调节宽度，双击恢复默认": "Drag to resize; double-click to reset",
    "拖拽 .crx 或 .zip 扩展包到此处，或点击选择本地文件": "Drop a .crx or .zip extension here, or click to browse",
    "拖拽或点击上传扩展包": "Drop or click to upload extension",
    "拖拽本地视频 (.mp4/.mov)、图片 (.jpg/.png/.webp) 或 .txt/.md 文案到此": "Drop local videos (.mp4/.mov), images (.jpg/.png/.webp), or .txt/.md copy here",
    "拖拽目标元素不可见：": "Drag target element not visible: ",
    "拖拽起点元素不可见：": "Drag source element not visible: ",
    "招聘岗位 / 供需分类黄页信息": "Jobs / Classifieds & directories",
    "招聘岗位 / 分类黄页": "Jobs / Classifieds",
    "招聘岗位 / 分类黄页信息": "Job Postings / Classifieds",
    "拟人填入托管账密/2FA ·": "Human-fill managed credentials/2FA ·",
    "拟人填入账密 / 2FA": "Human-Fill Credentials / 2FA",
    "拟人敲入文案草稿": "Human-type copy draft",
    "拟人滑动轮数": "Human-like scroll passes",
    "拟人点击": "Human Click",
    "拟人点击 ·": "Human click ·",
    "拟人点击元素": "Human-click element",
    "拟人轨迹点击元素": "Human-trajectory click element",
    "拟人输入 (": "Human-type (",
    "拟人输入「": "Human-type \"",
    "拟人输入文案「": "Human-type copy \"",
    "拦截": "Block",
    "持续爆单": "Scaling sales",
    "持续爆单转化": "Scaling conversions",
    "挂入": "Attach",
    "指定代理 ·": "Assigned proxy ·",
    "指定代理已更新，请重新启动": "Assigned proxy updated; please relaunch",
    "指定具体窗口（可多选）": "Select windows (multi-select)",
    "指定创作者后台 URL（留空自动匹配对应平台上传页）": "Creator Studio URL (leave blank to auto-match upload page)",
    "指定巡检侦察窗口（可选）": "Scout window (optional)",
    "指定文本均已定位": "All target text located",
    "指定文本未核对": "Target text unverified",
    "指定时间单次执行": "Run once at scheduled time",
    "指定标签页；续读时使用首次结果中的 target_id。": "Target tab; use target_id from the initial result to continue reading.",
    "指定的浏览器窗口不存在": "Specified browser window not found",
    "指纹": "Fingerprint",
    "指纹实测与 Claude / Codex MCP": "Fingerprint Check & Claude / Codex MCP",
    "指纹实测探针 ↗": "Fingerprint Probe ↗",
    "指纹尚未对齐宿主机原生 GPU 画像，点击下方「一键加固指纹」即可修复": "Fingerprint is not yet aligned to the host's native GPU profile; click \"One-Click Harden\" below to fix",
    "指纹已加固 · 待绑代理": "Fingerprint Hardened · Proxy Unbound",
    "指纹已重置": "Fingerprint reset",
    "指纹窗口、住宅代理池与加密保险箱": "Fingerprint Windows, Residential Proxies & Encrypted Vault",
    "按": "By",
    "按 AI 平台筛选": "Filter by AI platform",
    "按下按键 `": "Press key `",
    "按下键盘按键 ·": "Press keyboard key ·",
    "按业务线、社媒赛道或店铺团队归类浏览器环境": "Organize browser profiles by business line, social niche, or store team",
    "按代理出口地区设置时区和网站首选语言": "Set timezone and preferred language from proxy exit region",
    "按你勾选或填写的字段名从网页正文中自动提取对应文字与数值。": "Automatically extract matching text and values from the page body using your checked or entered field names.",
    "按关键词搜索": "Search by keyword",
    "按分组选择（可多选）": "Select by group (multi-select)",
    "按固定间隔批量检测代理连通性、延迟与出口 IP 变动，提前拦截掉线或漂移节点": "Batch-check proxy connectivity, latency, and exit IP changes at fixed intervals to catch offline or drifting nodes early",
    "按寄样阶段筛选": "Filter by sample stage",
    "按工单状态筛选": "Filter by ticket status",
    "按常用场景快速新建采集": "Quick-create collection from preset",
    "按平台一键新建窗口": "Create window by platform",
    "按平台筛选": "Filter by platform",
    "按操作类型筛选日志": "Filter logs by action",
    "按时间片波次调度后台任务，闲置或超额窗口自动保存标签页与 Cookie 换出至磁盘": "Schedules background tasks in time-sliced waves; idle or excess windows save tabs and cookies and swap to disk",
    "按状态筛选": "Filter by status",
    "按电商平台一键新建防关联店铺": "Create isolated store by platform",
    "按电商平台筛选": "Filter by store platform",
    "按窗口养号计划推进": "Follow window warm-up plan",
    "按窗口筛选": "Filter by window",
    "按窗口读取页面和截图，每批最多": "Read pages and screenshots per profile, max per batch ",
    "按立项阶段筛选": "Filter by project stage",
    "按网址抓取": "Scrape by URL",
    "按自然语言指令自动唤醒窗口巡检通知、私信或后台动态，支持只读安全与 Solo 全权模式": "Automatically wakes windows from natural-language prompts to check notifications, DMs, or dashboards; supports Read-Only and Solo modes",
    "按读取顺序列出不同窗口的 ID。": "List profile IDs in read order.",
    "按采集任务筛选": "Filter by collection task",
    "按采集类型筛选": "Filter by collection type",
    "按键": "Keypress",
    "按键 ·": "Keypress ·",
    "捕获窗口实时画面 ·": "Capture live window view ·",
    "换一套指纹配置": "Regenerate fingerprint",
    "排列": "Arrange",
    "排列已打开窗口": "Arrange Open Windows",
    "排列桌面浏览器窗口": "Arrange desktop browser windows",
    "排列窗口": "Tile windows",
    "排期任务不存在": "Scheduled task does not exist",
    "排期任务到点将按时间片静默唤醒并在完成后自动换出": "Scheduled tasks wake silently in time slices and swap back out on completion",
    "排期任务已更新": "Schedule updated",
    "排期标题": "Schedule title",
    "排除": "Exclude",
    "探测失败": "Probe failed",
    "探测接口 JSON 响应无效": "Invalid JSON response from probe endpoint",
    "探测接口返回空内容": "Probe endpoint returned empty response",
    "接口地址 Base URL 必须以 http:// 或 https:// 开头": "API Base URL must start with http:// or https://",
    "接口地址（Base URL）": "Endpoint (Base URL)",
    "接口失败：": "API failed: ",
    "接口返回 HTTP": "API returned HTTP",
    "控制台端口须在 1 到 65535 之间": "Console port must be between 1 and 65535",
    "推文格式": "Post Format",
    "推荐流": "Recommended Feed",
    "推荐流自然浏览": "Organic feed browsing",
    "推荐流阅读": "Feed Browsing",
    "推进社媒阶梯养号模版": "Advance tiered social warm-up template",
    "推送频率": "Push Frequency",
    "提供代理密码时必须包含用户名": "Username is required when a proxy password is provided",
    "提供代理密码时必须填写用户名": "Please enter a username when providing a proxy password",
    "提供密码时需要填写用户名": "Username is required when a password is provided",
    "提前上传视频、图片与文案设定发布时间，到点自动唤醒窗口发帖、发完自动休眠省内存": "Upload videos, images, and copy ahead of time and schedule a publish time—profiles wake automatically to post, then sleep to save memory",
    "提及": "Mentions",
    "提取内容类型": "Extraction Type",
    "提取到的内容": "Extracted Content",
    "提取商品标题、价格、星级评分、评价数与买家高频差评。": "Extract product title, price, star rating, review count, and top buyer complaints.",
    "提取字段（点击可增删，切换上方类型自动匹配）": "Fields to extract (click to add or remove; auto-matched when switching type above)",
    "提取岗位或供需标题、薪资/预算报价、发布方、地点与详情链接。": "Extract job or listing title, salary/budget, poster, location, and detail URL.",
    "提取帖子与高赞评论里的差评槽点、求推荐原话与阅读互动量。": "Extract pain points, recommendation requests, and engagement metrics from posts and top comments.",
    "提取文章标题、发布日期、正文字数与干净 Markdown 全文，适合存知识库或改写素材。": "Extract article title, publish date, word count, and clean full Markdown—ideal for knowledge bases or rewriting.",
    "提取海外独立站或行业名录里的公司名、公开邮箱、电话与社媒主页链接。": "Extract company name, public email, phone, and social links from DTC sites or industry directories.",
    "提取要求": "Extraction Criteria",
    "提取要求：": "Extraction criteria: ",
    "提取达人账号、粉丝数、公开合作邮箱与主页简介，支持一键转去社媒跟进。": "Extract creator handle, follower count, business email, and bio, with one-click social follow-up.",
    "提取：商品价格 / 差评": "Extract: Product Prices / Negative Reviews",
    "提取：官网邮箱 / 电话": "Extract: Website Emails / Phone Numbers",
    "提取：文章正文转 Markdown": "Extract: Article Body to Markdown",
    "提取：网页列表 / 表格": "Extract: Web Lists / Tables",
    "提取：评论区舆情痛点": "Extract: Comment Sentiment & Pain Points",
    "提取：达人账号 / 粉丝 / 邮箱": "Extract: Creator Handle / Followers / Email",
    "提示": "Tip",
    "提示：导入 Cookie 后绑定同国家的固定代理 IP 打开，即可直接保持已登录状态。": "Tip: After importing Cookies, bind a static proxy IP in the same country before opening to stay signed in.",
    "搜索代理名称、地址或出口 IP": "Search proxy name, host, or exit IP",
    "搜索关键词（每行 1 个词，支持批量搜多个关键词）": "Search keywords (one per line for batch search)",
    "搜索分组名称": "Search group name",
    "搜索分组名称…": "Search group name…",
    "搜索历史对话": "Search chat history",
    "搜索回收站环境": "Search Trash profiles",
    "搜索字段": "Search fields",
    "搜索标题、回复摘要或关联窗口…": "Search title, reply summary, or linked profile…",
    "搜索环境": "Search profiles",
    "搜索环境名称": "Search profile name",
    "搜索窗口名称、账号或备注…": "Search profile name, account, or notes…",
    "搜索赛道关键词模拟完播停留，前 3 天禁发帖，自然打上垂类推荐标签": "Search niche keywords and simulate full watches and dwell time; no posting for the first 3 days to organically build niche tags",
    "搜索邮箱、账号或关键词…": "Search email, account, or keyword…",
    "撞 IP 已拦截": "IP Collision Blocked",
    "播报": "Broadcast",
    "操作日志列表": "Activity Log",
    "操作账号与最终发布前均需人工审批": "Manual approval required before account actions and final publishing",
    "支持 AI 智能体指令、自定义多步网页动作流、阶梯养号、代理巡检与细粒度无人值守权限授权": "Supports AI agent prompts, custom multi-step web flows, tiered warm-up, proxy health checks, and fine-grained unattended permissions",
    "支持 HTTP、HTTPS 和 SOCKS5（含账号密码）。密码由本地代理桥转发，不会写入浏览器命令行。": "Supports HTTP, HTTPS, and SOCKS5 (with authentication). Passwords are routed via the local proxy bridge and never passed on the browser command line.",
    "支持 Hubstudio 单环境导出的 TXT / JSON、Playwright 和 Netscape 文件。": "Supports Hubstudio single-profile TXT/JSON exports, Playwright, and Netscape files.",
    "支持 JSON / Netscape": "Supports JSON / Netscape",
    "支持平台预置模版与自定义站点/周期模版，点击「使用模版」勾选窗口开始养号": "Supports platform presets and custom site/schedule templates. Click \"Use Template\" and select profiles to start warm-up.",
    "支持按网址、按关键词搜索、抓目录子链接与 AI 自由提取；可一键导出 Excel、Markdown 或保存网页截图": "Supports URL scraping, keyword search, index sublink crawling, and AI freeform extraction; export to Excel, Markdown, or save page screenshots in one click",
    "支持的导入格式": "Supported import formats",
    "支持的格式": "Supported formats",
    "支持直接粘贴代理商提供的连接信息": "Supports pasting connection details directly from your proxy provider",
    "收起右侧中控栏": "Collapse right control panel",
    "收起外部桌面窗口，仅在 Moltskin 内操控": "Hide external desktop window and control within Moltskin only",
    "改好评": "Review Recovery",
    "放大操控": "Expand View",
    "放大进入大屏可交互投屏": "Expand to full interactive screen view",
    "故障": "Fault",
    "数据体检": "Data Health Check",
    "数据来源 · IPinfo": "Source · IPinfo",
    "数据来源方式": "Data Source",
    "数据采集": "Data Scraping",
    "数据采集工作台": "Data Scraping Workspace",
    "数量": "Count",
    "文件不存在": "File does not exist",
    "文件中没有 Cookie。如需清空，请使用清除操作": "No cookies found in file. Use the Clear action to empty cookies.",
    "文件中没有代理记录。": "No proxy records found in file.",
    "文件内容无法解码": "Unable to decode file contents",
    "文件夹（可选）": "Folder (optional)",
    "文件超过 2 MiB，请拆分后再选择。": "File exceeds 2 MiB. Please split it before selecting.",
    "文章 / 新闻 / 博客正文转 Markdown": "Article / News / Blog Body to Markdown",
    "文章 / 新闻正文转 Markdown": "Article / News to Markdown",
    "文章 / 新闻转 Markdown": "Article / News to Markdown",
    "文章标题": "Article Title",
    "文章正文转 Markdown": "Article Body to Markdown",
    "新分组名称": "New group name",
    "新加坡": "Singapore",
    "新加坡及亚太英语科技受众": "Singapore & APAC English-speaking tech audience",
    "新加坡静态 ISP · 144.225.200.9": "Singapore Static ISP · 144.225.200.9",
    "新号冷启动防呆锁拦截：窗口「": "New-account cold-start safeguard blocked: profile \"",
    "新增保险箱凭证": "Add Vault Credential",
    "新增盯防商品": "Add Monitored Product",
    "新对话": "New Chat",
    "新建 / 绑定店铺": "Create / Bind Store",
    "新建 / 绑定跨境店铺": "Create / Bind Cross-Border Store",
    "新建 / 绑定防关联跨境店铺": "Create / Bind Isolated Cross-Border Store",
    "新建定制任务": "New Custom Task",
    "新建定制化定时任务": "New Custom Scheduled Task",
    "新建定时发帖": "New Scheduled Post",
    "新建并选中": "Create & Select",
    "新建标签页": "New Tab",
    "新建独立防关联店铺窗口（推荐）": "Create Isolated Store Profile (Recommended)",
    "新建独立防封稳定窗口（推荐）": "Create Isolated Anti-Ban Profile (Recommended)",
    "新建社媒排期": "New Social Schedule",
    "新建窗口时点击左下角「一键随机生成指纹配置」，可生成彼此匹配的系统、高熵 Client Hints、ANGLE 显卡、Canvas/Audio 微噪声与 WebRTC 保护。在「社媒与账号」里保存账密与 2FA 密钥后，窗口起始页会实时显示 6 位动态码并支持一键拟人填表。": "Click \"Randomize Fingerprint\" at the bottom-left when creating a profile to generate matched OS, high-entropy Client Hints, ANGLE GPU, Canvas/Audio micro-noise, and WebRTC protection. Once credentials and 2FA keys are saved in \"Social & Accounts\", the profile start page displays live 6-digit codes with one-click human-like autofill.",
    "新建网页采集": "New Web Scrape",
    "新建自定义养号模版": "New Custom Warm-Up Template",
    "新建采集": "New Scrape",
    "新标签页": "New Tab",
    "新版本安装包已下载校验完成": "Update package downloaded and verified",
    "新版本签名校验未通过，已安全中止替换": "New version signature verification failed; replacement safely aborted",
    "旗舰店": "Flagship Store",
    "无 SOP": "No SOP",
    "无其他店铺共用该代理或出口 IP": "No other stores share this proxy or exit IP",
    "无后缀": "No suffix",
    "无响应": "No response",
    "无头（后台）": "Headless (Background)",
    "无截图": "No screenshot",
    "无损升级 · 完整保留本地环境与登录态": "Seamless upgrade · Keeps all local profiles and sessions intact",
    "无效": "Invalid",
    "无效的养号预设": "Invalid account-warming preset",
    "无效的处理状态": "Invalid processing status",
    "无效的寄样履约阶段": "Invalid sample fulfillment stage",
    "无效的工单状态": "Invalid ticket status",
    "无效的选品阶段": "Invalid product-selection stage",
    "无法保存环境：": "Unable to save profile: ",
    "无法启动 Moltskin Chromium：": "Unable to launch Moltskin Chromium: ",
    "无法启动浏览器进程：": "Unable to start browser process: ",
    "无法在本机内核读取预览，请检查所选 Chromium 是否可用。": "Unable to read preview with local kernel; check that the selected Chromium build is available.",
    "无法建立本地代理桥：": "Unable to establish local proxy bridge: ",
    "无法探测本机公网出口 IP": "Unable to detect local public exit IP",
    "无法确认浏览器进程归属，请稍后重试": "Unable to verify browser process ownership; please try again later",
    "无法获取当前代理出口 IP，已阻止进入卖家后台": "Unable to retrieve current proxy exit IP; Seller Central access blocked",
    "无法访问麦克风，请允许麦克风权限": "Microphone access denied; please allow microphone permission",
    "无法识别代理格式，请检查主机与端口": "Unrecognized proxy format; check host and port",
    "无法识别此 Cookie 导出文件": "Unrecognized cookie export file",
    "无法读取文件，请选择 UTF-8 编码的文本文件。": "Unable to read file; please select a UTF-8 encoded text file.",
    "无法读取此环境的 Chromium 数据版本。": "Unable to read Chromium data version for this profile.",
    "无法连接后台浏览器": "Unable to connect to background browser",
    "无法连接本地浏览器调试端口：": "Unable to connect to local browser debug port: ",
    "无法连接目标节点": "Unable to connect to target node",
    "无痕读取页面结构 ·": "Silently read page structure ·",
    "日": "Day",
    "日历视图": "Calendar View",
    "日常均播量": "Avg. Daily Views",
    "日常浏览：": "Daily browsing: ",
    "日常预热：": "Daily warm-up: ",
    "日语": "Japanese",
    "早安，窗外已是万里": "Good morning—clear skies beyond the window",
    "早间错峰批量开窗": "Morning Staggered Batch Launch",
    "时区 · 语言 · WebRTC": "Timezone · Language · WebRTC",
    "时区/WebRTC": "Timezone / WebRTC",
    "时区偏差": "Timezone Offset",
    "时间格式应为 HH:MM": "Time format must be HH:MM",
    "时间片与智能内存池": "Time-Slicing & Smart Memory Pool",
    "时间片任务执行完毕": "Time-sliced tasks completed",
    "时间片执行中 (": "Time-slice running (",
    "时间片波次并发": "Time-Sliced Wave Concurrency",
    "时间片波次调度": "Time-Sliced Wave Scheduling",
    "时间片轮转执行": "Time-Sliced Round-Robin Execution",
    "时间片运行中": "Time-slice running",
    "星级评分": "Star Rating",
    "昨天": "Yesterday",
    "是否允许用户同时勾选多个窗口，默认 true": "Allow selecting multiple profiles at once (default: true)",
    "是（后台运行）": "Yes (Run in background)",
    "昵称": "Nickname",
    "显卡渲染": "GPU Renderer",
    "显示/隐藏密钥": "Show/Hide Key",
    "显示或隐藏密码": "Show or hide password",
    "显示的列": "Visible Columns",
    "显示窗口": "Show Window",
    "晨光初起，窗已推开": "Morning light breaks—the window is open",
    "智能休眠": "Smart Sleep",
    "智能休眠释放内存（保留标签）": "Smart Sleep to Free Memory (Keep Tabs)",
    "智能内存池与时间片策略已保存": "Smart memory pool and time-slicing policy saved",
    "智能粘贴代理与直连模式": "Smart-Paste Proxy & Direct Mode",
    "智能粘贴识别（支持直接粘贴 Decodo/Oxylabs 等代理商 curl -U ... -x ... 命令或 host:port:user:pass）": "Smart-paste detection (paste curl -U ... -x ... commands from providers like Decodo/Oxylabs or host:port:user:pass)",
    "智能粘贴识别（粘贴购买的代理自动切换并填充，支持 curl 命令）": "Smart-paste detection (paste purchased proxy details to auto-switch and fill; supports curl commands)",
    "智能识别并入库": "Auto-Detect & Save",
    "暂不发布": "Don't Publish Yet",
    "暂不绑定（可在列表行内一键绑定独享代理）": "Skip for now (bind a dedicated proxy inline later)",
    "暂不绑定（稍后在行内绑定纯净住宅 IP）": "Skip for now (bind a clean residential IP inline later)",
    "暂无休眠窗口": "No sleeping profiles",
    "暂无养号中的窗口，点击上方预置模版的「使用模版」即可添加": "No profiles warming up. Click \"Use Template\" on a preset above to add one.",
    "暂无分组": "No Groups",
    "暂无匹配的 AI 窗口": "No matching AI profiles",
    "暂无匹配的社媒环境记录": "No matching social profiles",
    "暂无历史对话，发送消息后将自动保存": "No chat history yet. Conversations save automatically once you send a message.",
    "暂无可排列的桌面窗口": "No desktop windows available to arrange",
    "暂无可用小号窗口": "No available alt profiles",
    "暂无待跟进的询盘或舆情线索": "No pending inquiries or sentiment leads",
    "暂无日志": "No logs yet",
    "暂无浏览器窗口": "No browser profiles",
    "暂无版本记录": "No version history",
    "暂无窗口": "No profiles",
    "暂无网页采集任务": "No web scraping tasks",
    "暂无计划": "No schedule yet",
    "暂无跨境店铺": "No cross-border stores",
    "暂无运行中的浏览器窗口。": "No running browser profiles.",
    "暂时无法获取": "Temporarily unavailable",
    "暂未分配": "Unassigned",
    "更多操作": "More Actions",
    "更多模型接口": "More Model Providers",
    "更新保险箱凭证": "Update Vault Credential",
    "更新包开发者签名主体不匹配，已拦截替换": "Update package developer signature mismatch; replacement blocked",
    "更新时间": "Updated At",
    "更新系统设置": "Update System Settings",
    "更新镜像挂载失败或未找到 Moltskin.app": "Failed to mount update image or Moltskin.app not found",
    "更早": "Earlier",
    "替换（校验通过后覆盖此环境）": "Replace (overwrite this profile once verified)",
    "最多 4 个逻辑处理器、4 GiB 近似设备内存": "Up to 4 logical processors, ~4 GiB device memory",
    "最大并发驻留": "Max Concurrent Active",
    "最新爆款贴播放量（≥2.2 倍均播自动标红）": "Latest Viral Post Views (highlighted red at ≥2.2× avg)",
    "最近打开": "Last Opened",
    "最近打开时间": "Last Opened",
    "最高（固定静态 ISP 独享出口）": "Highest (dedicated static ISP exit)",
    "月历视图": "Month View",
    "有头 Chromium 的首个标签页显示当前环境的工作台，无头 Chromium 打开空白页。": "Headed Chromium opens the profile workspace in the first tab; headless Chromium opens a blank page.",
    "有头（显示窗口）": "Headed (Show Window)",
    "有效": "Valid",
    "服务未提供": "Service Unavailable",
    "服务重启时发现进程已不存在": "Process no longer existed when service restarted",
    "未从该接口地址获取到可用模型列表": "No available models retrieved from this endpoint",
    "未分类": "Uncategorized",
    "未分组（不归属任何分组）": "Ungrouped (no group assigned)",
    "未分配对应文本": "No matching text assigned",
    "未取得": "Unavailable",
    "未命名": "Untitled",
    "未命名凭证": "Untitled Credential",
    "未固定硬件画像": "Hardware profile unpinned",
    "未在 curl 命令中识别到 -x / --proxy / --socks5 代理参数": "No -x / --proxy / --socks5 proxy flag found in curl command",
    "未填写": "Not set",
    "未填账号": "No Account",
    "未就绪": "Not ready",
    "未开启保护": "Unprotected",
    "未归组": "Ungrouped",
    "未归组环境": "Ungrouped Profiles",
    "未归组窗口": "Ungrouped Profiles",
    "未找到匹配元素：": "Matching element not found: ",
    "未找到匹配的对话记录": "No matching chat records found",
    "未找到可用于采集的非店铺隔离窗口": "No non-store isolated profile found for scraping",
    "未找到可用于采集的非店铺隔离窗口，请先创建采集号池窗口": "No non-store isolated profile found for scraping; create a scraper pool profile first",
    "未找到对应窗口": "Matching profile not found",
    "未找到拖拽目标元素：": "Drag target element not found: ",
    "未找到拖拽起点元素：": "Drag source element not found: ",
    "未找到有效的代理地址": "No valid proxy address found",
    "未找到标签页": "Tab not found",
    "未找到滚动容器：": "Scroll container not found: ",
    "未找到环境：": "Profile not found: ",
    "未找到输入框：": "Input field not found: ",
    "未找到适用于当前系统的安装包附件，请前往 GitHub Releases 手动下载": "No installer asset found for this OS; please download manually from GitHub Releases",
    "未接收到录音数据": "No audio recording data received",
    "未提供": "Not provided",
    "未收到有效的 IP 地址": "No valid IP address received",
    "未检测到可见登录框": "No visible login form detected",
    "未知": "Unknown",
    "未知地区": "Unknown Region",
    "未知的 WebRTC 策略设置": "Unknown WebRTC policy setting",
    "未知的启动窗口大小": "Unknown startup window size",
    "未知的图形隐私设置": "Unknown graphics privacy setting",
    "未知的地理位置访问设置": "Unknown geolocation access setting",
    "未知的字体访问设置": "Unknown font access setting",
    "未知的屏幕预设": "Unknown screen preset",
    "未知的工具调用：": "Unknown tool call: ",
    "未知的平台预设": "Unknown platform preset",
    "未知的摄像头与麦克风访问设置": "Unknown camera & microphone access setting",
    "未知的显卡预设": "Unknown GPU preset",
    "未知的浏览器时区": "Unknown browser timezone",
    "未知的硬件信息设置": "Unknown hardware info setting",
    "未知的网站首选语言": "Unknown preferred site language",
    "未知窗口": "Unknown Profile",
    "未绑": "Unbound",
    "未绑代理": "No Proxy",
    "未绑代理 IP": "No Proxy IP",
    "未绑代理或 IP 异常 · 禁止打开": "No Proxy or IP Issue · Launch Blocked",
    "未绑定": "Unbound",
    "未绑定 2FA 密钥": "2FA key not bound",
    "未绑定代理 IP（已禁止本机直连）": "No proxy IP bound (direct local connection blocked)",
    "未绑定独立代理 IP，多账号直连存在同出口关联风险": "No dedicated proxy IP bound; direct multi-account access risks shared-exit linkage",
    "未绑定独立代理（本机直连易触发地区风控）": "No dedicated proxy bound (direct local connection may trigger geo-risk checks)",
    "未绑定目标窗口，已完成排期标记": "No target profile bound; marked as scheduled",
    "未绑定窗口": "Unbound Profile",
    "未能加载历史对话": "Failed to load chat history",
    "未能获取本机公网 IP": "Failed to detect local public IP",
    "未能解析出口国家代码，请人工核对下方归属地": "Could not resolve exit country code; please verify the location below manually",
    "未获批准前不会执行操作": "No actions will run until approved",
    "未获批准前不会触发提交": "No submission will trigger until approved",
    "未识别": "Unrecognized",
    "未识别到有效书签，支持 HTML 书签文件或「名称 | https://...」格式": "No valid bookmarks detected; supports HTML bookmark files or \"Name | https://...\" format",
    "未跟进": "Pending",
    "未连通": "Disconnected",
    "未配置": "Not configured",
    "未配置密钥": "API Key Missing",
    "未锁固定 IP": "No static IP locked",
    "未验证": "Unverified",
    "本土 ISP": "Local ISP",
    "本土宽带 / ISP": "Local Broadband / ISP",
    "本地代理桥未能绑定端口": "Local proxy bridge failed to bind port",
    "本地兼容性预览设置": "Local Compatibility Preview Settings",
    "本地加密凭证": "Local Encrypted Credentials",
    "本地离线库": "Local Offline DB",
    "本地素材文件不存在：": "Local asset file does not exist: ",
    "本地素材文件为空：": "Local asset file is empty: ",
    "本地解包 Chromium 扩展，分配窗口后在启动时自动加载。": "Unpacked local Chromium extension; auto-loads on launch once assigned to a profile.",
    "本地调试端口响应异常": "Abnormal response from local debug port",
    "本地调试端口拒绝连接：": "Local debug port connection refused: ",
    "本地调试端口握手中断": "Local debug port handshake interrupted",
    "本地预览失败：": "Local preview failed:",
    "本地预览正在运行，请稍后重试。": "Local preview is already running; please try again later.",
    "本月": "This Month",
    "本月暂无发布排期，可点击右上角「批量拖入素材」「新建排期」或直接将视频图片拖入日期格子": "No posts scheduled this month. Click \"Batch Drop Media\" or \"New Schedule\" at the top right, or drag videos/images directly onto a date cell.",
    "本机": "Local",
    "本机 Chromium 暂不可用，可先保存环境配置。": "Local Chromium is currently unavailable; you can still save the profile configuration.",
    "本机出口": "Local Exit",
    "本机出口检测失败": "Local exit check failed",
    "本机尚无可用内核。": "No browser kernel available locally.",
    "本机已禁用启动时打开本地页面。": "Opening local pages on startup is disabled on this device.",
    "本机所有环境、代理、保险箱与 AI 执行记录": "All local profiles, proxies, vault items, and AI execution logs",
    "本机系统网络": "Local System Network",
    "本机缺少默认内核，请选择一个已安装版本。": "Default kernel missing on this device; please select an installed version.",
    "本机运行环境": "Local Runtime",
    "本次创建将使用的自洽指纹配置": "Consistent fingerprint profile to be used on creation",
    "本次启动": "This Launch",
    "本次指定了": "Specified ",
    "本窗口参数": "Profile Parameters",
    "本窗口环境指纹摘要": "Profile Fingerprint Summary",
    "本轮任务意图：": "Current task intent: ",
    "本轮成功跑通的操作序列：": "Successful action sequence in this round: ",
    "机房 IP 预警": "Datacenter IP Warning",
    "机房IP": "Datacenter IP",
    "条": "items",
    "条 Cookie：": " cookies: ",
    "条内容连续 0 播/极低曝光（7天播放": " posts with consecutive 0 views / ultra-low reach (7d views",
    "条规则 ·": " rules ·",
    "条轨迹）": " traces)",
    "来源平台": "Source Platform",
    "来源网页 / 采集窗口": "Source Page / Scraping Profile",
    "极客轨迹": "Geek Trail",
    "极易触发拦截或封号": "High risk of blocks or account bans",
    "极简自然光穿搭与工作室陈列号 (@aura.lookbook)。审美干净克制，偏爱暖色调与亚麻金属质感词，结尾带 #minimalstyle #lookbook。": "Minimalist natural-light outfit and studio lookbook account (@aura.lookbook). Clean, restrained aesthetic favoring warm tones, linen, and metallic textures, ending with #minimalstyle #lookbook.",
    "架构": "Architecture",
    "柏林": "Berlin",
    "查看": "View",
    "查看/复制密码": "View/Copy Password",
    "查看、筛选所有抓下来的达人邮箱、客户联系方式与评价数据，支持一键复制邮箱或导出 Excel (CSV)": "View and filter all scraped creator emails, customer contacts, and review data; copy emails in one click or export to Excel (CSV)",
    "查看一段时间内各环境的启动频次与分布": "View profile launch frequency and distribution over time",
    "查看主页": "View Profile",
    "查看全部 ${sorted.length} 个窗口": "View all ${sorted.length} profiles",
    "查看全部 6 个窗口": "View all 6 profiles",
    "查看完整硬件与图形实测": "View full hardware & graphics diagnostics",
    "查看开店检测页效果": "Preview Store Check Page",
    "查看当前浏览器实测值": "View Live Browser Values",
    "查看指纹设置": "View Fingerprint Settings",
    "查看效果": "Preview",
    "查看智能内存池与闲置休眠状态": "View smart memory pool and idle sleep status",
    "查看浏览器窗口": "View Browser Window",
    "查看窗口 #${seq} · ${esc(m.name)}": "View Profile #${seq} · ${esc(m.name)}",
    "查看窗口 #1 · TikTok · 短视频主号": "View Profile #1 · TikTok · Short-Video Main",
    "查看窗口 #10 · Telegram · 频道运营号": "View Profile #10 · Telegram · Channel Ops",
    "查看窗口 #11 · Claude": "View Profile #11 · Claude",
    "查看窗口 #12 · Demo US Shop": "View Profile #12 · Demo US Shop",
    "查看窗口 #2 · X · 推文运营号": "View Profile #2 · X · Tweet Ops",
    "查看窗口 #3 · Instagram · 视觉种草号": "View Profile #3 · Instagram · Visual Discovery",
    "查看窗口 #7 · Reddit · 社区口碑号": "View Profile #7 · Reddit · Community Advocacy",
    "查看窗口 #8 · Pinterest · 灵感图钉号": "View Profile #8 · Pinterest · Idea Pins",
    "查看窗口 #9 · Discord · 社群管理号": "View Profile #9 · Discord · Community Admin",
    "查看结果 →": "View Results →",
    "查询失败": "Lookup failed",
    "查询当前所有指纹浏览器窗口环境（返回序号 seq、profile_id、名称、社媒平台 social_platform、账号用户名 account_username、运行状态 status、代理 IP，以及该窗口是否存有独立记忆 has_memory）。当用户提到某个平台或账号时，请先调用此工具。": "Query all current anti-detect browser profiles (returns seq, profile_id, name, social_platform, account_username, status, proxy IP, and has_memory). Call this tool first whenever the user mentions a specific platform or account.",
    "查询渠道": "Lookup Channel",
    "标准取证与投诉三步流程": "3-Step Standard Evidence & Complaint Flow",
    "标准操作流程 SOP": "Standard Operating Procedure (SOP)",
    "标签已更新": "Tags updated",
    "标签（逗号分隔，留空清除）": "Tags (comma-separated, leave blank to clear)",
    "标记已跟进": "Mark Followed Up",
    "标题": "Title",
    "标题：": "Title: ",
    "校验锁定": "Verify & Lock",
    "校验附件：": "Verifying asset: ",
    "样品在途": "Sample in Transit",
    "样品快递单号（USPS / UPS / 云途）": "Sample Tracking # (USPS / UPS / YunTu)",
    "样品运输中": "Sample Shipping",
    "核": "Cores",
    "核对具体字段时传入页面上的字面标签；在整篇正文中查找第一处命中，返回原文片段。命中标签本身不能证明读到了值。": "Pass the literal page label when checking a specific field; searches for the first match across the full body text and returns the raw snippet. Matching the label alone does not prove the value was read.",
    "核对正文字段需要开启 include_text": "Checking body fields requires enabling include_text",
    "核对目标窗口与待执行动作无误后并发放行": "Verify the target profile and pending action, then approve to run",
    "核对目标窗口与待执行动作无误后继续": "Verify the target profile and pending action before continuing",
    "核心 Listing 防跟卖与购物车监控": "Core Listing Hijack & Buy Box Monitor",
    "核心垂类": "Core Verticals",
    "格式不正确的字段：": "Malformed field(s): ",
    "检查新版本失败，请确认网络可访问 GitHub（": "Update check failed; ensure your network can reach GitHub (",
    "检查更新": "Check for Updates",
    "检查更新失败": "Update check failed",
    "检测中": "Checking",
    "检测中…": "Checking…",
    "检测代理连通、IP 类型与防降智指纹": "Check proxy connectivity, IP type, and anti-detection fingerprint",
    "检测全部 IP": "Check All IPs",
    "检测全部店铺 IP": "Check All Store IPs",
    "检测到代理未连通或出口 IP 变动！尚未向卖家后台发送任何请求，请先修复代理。": "Proxy disconnected or exit IP changed! No requests were sent to Seller Central—please fix the proxy first.",
    "检测到站点验证页 (": "Site verification page detected (",
    "检测到访问频控或人机校验提示，已自动熔断保护并切换窗口": "Rate limit or anti-bot challenge detected; circuit breaker tripped and switched profile",
    "检测失败：": "Check failed:",
    "检测通过（含风险提示）": "Passed (with warnings)",
    "检索浏览器环境列表": "List browser profiles",
    "槽位": "Slot",
    "模型名称过长": "Model name is too long",
    "模型服务商": "Model Provider",
    "模拟自然停留": "Simulate Natural Dwell",
    "模版名称": "Template name",
    "模版说明（选填）": "Template description (optional)",
    "横向平铺": "Tile horizontally",
    "次": "times",
    "次保存换出": "saves before rotating",
    "次分配": "allocations",
    "正在下载 v": "Downloading v",
    "正在从已打开的社媒窗口同步最新粉丝数…": "Syncing latest follower counts from open social profiles…",
    "正在从已打开窗口提取当前页面…": "Extracting current page from open profile…",
    "正在关闭…": "Closing…",
    "正在加载…": "Loading…",
    "正在同步窗口画面…": "Syncing profile view…",
    "正在后台启动浏览器": "Launching browser in background",
    "正在听写（点击完成）": "Dictating (click to finish)",
    "正在听写，直接说话即可转为文字…": "Dictating — speak to transcribe…",
    "正在启动浏览器": "Launching browser",
    "正在处理": "Processing",
    "正在处理更新…": "Processing update…",
    "正在实测出口环境…": "Testing egress environment…",
    "正在导入…": "Importing…",
    "正在建立投屏…": "Starting screen mirror…",
    "正在录音，说完点击右侧红色按钮转写…": "Recording — click the red button on the right to transcribe…",
    "正在打开 CreepJS 并截图…": "Opening CreepJS & capturing screenshot…",
    "正在查询…": "Querying…",
    "正在校验出口国家与目标站点…": "Verifying exit country & target site…",
    "正在校验安装包完整性与数字签名…": "Verifying installer integrity and digital signature…",
    "正在校验浏览器时区与 WebRTC 防泄露…": "Checking browser timezone & WebRTC leak protection…",
    "正在核对当前出口 IP 是否与绑定值一致…": "Checking if exit IP matches pinned IP…",
    "正在核验出口环境…": "Verifying egress environment…",
    "正在检查…": "Checking…",
    "正在检测代理 IP…": "Checking proxy IP…",
    "正在检测代理出口 IP 与归属地…": "Checking proxy exit IP and location…",
    "正在检测代理连通性与出口归属地…": "Checking proxy connectivity and exit location…",
    "正在检测当前代理 IP…": "Checking current proxy IP…",
    "正在生成…": "Generating…",
    "正在自动重连…": "Reconnecting…",
    "正在识别本土宽带或云服务器机房 IP…": "Detecting residential ISP vs. datacenter IP…",
    "正在识别登录表单并拟人敲入…": "Detecting login form and typing naturally…",
    "正在识别语音…": "Transcribing audio…",
    "正在读取…": "Reading…",
    "正在读取内核信息…": "Reading kernel info…",
    "正在读取内核支持的设置…": "Reading supported kernel settings…",
    "正在读取内核设置…": "Reading kernel settings…",
    "正在读取回收站…": "Loading Trash…",
    "正在读取已安装内核…": "Reading installed kernels…",
    "正在读取本地测试页…": "Loading local test page…",
    "正在读取检查结果…": "Reading check results…",
    "正在读取预览选项…": "Loading preview options…",
    "正在连接 IPinfo…": "Connecting to IPinfo…",
    "正在连接下载服务器…": "Connecting to download server…",
    "正在逐个测试所有店铺的代理 IP 与防关联状态…": "Testing proxy IP and isolation status for all stores…",
    "正在通过 ipify 查询出口 IP…": "Looking up exit IP via ipify…",
    "正在通过所选渠道检测代理连通与出口归属地…": "Checking proxy connectivity and exit location via selected provider…",
    "正常": "Healthy",
    "正常加载": "Loaded normally",
    "正文字数": "Body word count",
    "正文摘要": "Body summary",
    "正面互动": "Positive engagement",
    "此 Chromium 环境已被其他进程打开": "This Chromium profile is already open in another process",
    "此启动方式默认打开空白页。": "Opens a blank page by default with this launch mode.",
    "此工作台链接无效或会话已结束，请从当前环境重新打开。": "This workbench link is invalid or the session has ended; please reopen it from the current profile.",
    "此批 Cookie 含有分区、容器或第一方限制，暂不支持导入或复制": "These cookies contain partitioned, container, or first-party restrictions and cannot be imported or copied yet",
    "此环境已使用 Chromium": "This profile already uses Chromium",
    "此环境的 Chromium 数据版本格式异常。": "Invalid Chromium data version format for this profile.",
    "此窗口固定的版本不可用。启动前请重新安装或选择其他版本。": "The pinned browser version for this profile is unavailable. Reinstall it or select another version before launching.",
    "此配置文件的格式版本为": "This config file uses format version",
    "每 60 分钟 · 全自动巡检": "Every 60 min · Auto-check",
    "每个搜索页自动点进前几条详情": "Auto-open top results on each search page",
    "每个新窗口独立生成自洽真实指纹画像": "Generate a unique, consistent fingerprint for each new profile",
    "每个标签须为 1 至 80 个字符的文本": "Each tag must be a string between 1 and 80 characters",
    "每个窗口的独立并发子任务列表": "Independent concurrent subtask list for each profile",
    "每天": "Daily",
    "每天多时段触发": "Multiple times daily",
    "每天定时（支持随机抖动）": "Daily schedule (with jitter)",
    "每小时代理池连通性与出口 IP 巡检": "Hourly proxy pool connectivity and exit IP check",
    "每批最多 500 条": "Up to 500 per batch",
    "每抓几页换小号": "Rotate alt account every N pages",
    "每日 10:00 · 跑完自动休眠": "Daily at 10:00 · Auto-sleep when done",
    "每日 11:00 ±15m · 自动休眠": "Daily at 11:00 ±15m · Auto-sleep",
    "每日 23:30 · 保留标签休眠": "Daily at 23:30 · Sleep with tabs kept",
    "每日 AI 智能体消息与通知巡检": "Daily AI agent messages and notifications check",
    "每日多个时间点（逗号分隔 HH:MM）": "Multiple daily times (comma-separated HH:MM)",
    "每日早晚各 1 次简报": "Morning & evening daily briefings (2x/day)",
    "每日社媒阶梯模版自动养号": "Daily tiered social account warm-up",
    "每日自然阅读行业动态并轻量互动，稳步提升职场号信誉度": "Read industry news and engage lightly each day to steadily build professional account trust",
    "每条 Cookie 必须是一个对象": "Each cookie must be an object",
    "每条错峰间隔（小时）": "Stagger interval (hours)",
    "每次最多导入 500 条代理": "Up to 500 proxies can be imported per batch",
    "每站点基准阅读停留秒数": "Base dwell time per site (sec)",
    "每行粘贴一条，默认 HTTP。选中的文件会追加到列表。": "Paste one per line (HTTP by default). Selected files will be appended to the list.",
    "每页停留(秒)": "Dwell per page (s)",
    "每页显示条数": "Items per page",
    "每页滑动轮数": "Scrolls per page",
    "毛利健康": "Healthy margin",
    "永久删除已开始，请重试永久删除。": "Permanent deletion already in progress; please retry permanent deletion.",
    "永久删除环境": "Delete profile permanently",
    "求推荐": "Seeking Recs",
    "求推荐原话": "Recommendation request quote",
    "汇总各平台窗口绑定账号、出口地区与粉丝变化": "Summarize bound accounts, exit regions, and follower changes across platforms",
    "没有 Cookie 内容": "No cookie content",
    "没有其他环境": "No other profiles",
    "没有其他环境可同步": "No other profiles available to sync",
    "没有匹配的浏览器窗口": "No matching browser profiles",
    "没有匹配的环境": "No matching profiles",
    "没有匹配的环境。": "No matching profiles.",
    "没有可导入的环境": "No profiles to import",
    "没有可检测的代理": "No proxies to check",
    "没有文件内容": "Empty file content",
    "没有正在运行的目标窗口": "No running target profile",
    "没有要更新的字段": "No fields to update",
    "法人主账号": "Legal Entity Master",
    "法人主账号防误触确认": "Legal entity primary account confirmation",
    "法人主账号（开窗二次确认）": "Primary account (confirm before launch)",
    "法人主账号（开窗前二次确认防误触）": "Primary account (require confirmation before launch)",
    "法人主账号：打开前将二次确认防误触": "Legal Entity Master: requires confirmation before opening",
    "法语": "French",
    "洛杉矶": "Los Angeles",
    "测 IP": "Test IP",
    "测 IP 绑定 →": "Check IP binding →",
    "测 IP 详情": "IP test details",
    "测算评估中": "Estimating…",
    "测试买来的代理通不通、是不是容易触发风控二审的云服务器机房 IP、有没有跟现有店铺撞 IP": "Check if purchased proxies are reachable, whether they use datacenter IPs prone to verification, or if they collide with existing stores",
    "测试代理 IP": "Test proxy IP",
    "测试处理器架构": "Test CPU architecture",
    "测试当前店铺代理 IP 通不通、是不是机房 IP、有没有与其他店铺撞 IP": "Check if the store's proxy IP is reachable, whether it's a datacenter IP, or if it collides with another store",
    "测试系统": "Test OS",
    "测速中…": "Testing speed…",
    "浏览": "Browse",
    "浏览 Explore 与 Reels 完播停留并收藏灵感帖，建立同调性推荐池": "Browse Explore and watch Reels in full, saving inspiration posts to tune your feed",
    "浏览同赛道长推串、添加书签与轻量互动，降低新号风控折叠率": "Read niche threads, bookmark posts, and engage lightly to reduce new-account throttling",
    "浏览器与系统": "Browser & OS",
    "浏览器在启动完成前退出（": "Browser exited before startup completed (",
    "浏览器实测": "Live browser check",
    "浏览器时区": "Browser Timezone",
    "浏览器未提供": "Not provided by browser",
    "浏览器正在初始化，请稍后再关闭": "Browser is initializing; please wait before closing",
    "浏览器环境列表": "Browser profiles",
    "浏览器窗口不存在": "Browser profile does not exist",
    "浏览器语言/时区未对齐海外代理区域": "Browser language/timezone does not match overseas proxy region",
    "浏览器调试连接已关闭": "Browser debug connection closed",
    "浏览器进程已退出，未取得退出码": "Browser process exited without an exit code",
    "浏览目标 Subreddit 长帖与随机 Upvote，前 4 天禁发主帖稳步提权": "Browse target subreddit posts and upvote selectively; avoid posting for the first 4 days to build karma safely",
    "海外": "Overseas",
    "海外地区": "Overseas Regions",
    "海外基础设施与全栈开发者": "Overseas Infra & Full-Stack Developers",
    "海外社媒矩阵": "Overseas Social Matrix",
    "海外社媒通用池（Wikipedia / BBC / Reddit / YouTube / IMDb）": "Global general pool (Wikipedia / BBC / Reddit / YouTube / IMDb)",
    "消除跨系统字体与着色器伪装破绽，提升 Cloudflare Turnstile 真机信誉度减少循环验证": "Eliminates cross-OS font and shader spoofing leaks, boosting Cloudflare Turnstile hardware trust and reducing verification loops",
    "深度下拉 5 屏（瀑布流）": "Deep scroll 5 screens (feed)",
    "深挖子页": "Crawl subpages",
    "添加代理": "Add proxy",
    "添加代理后可预览逐行检查结果": "Add proxies to preview line-by-line check results",
    "添加养号": "Add warm-up",
    "添加养号任务": "Add warm-up task",
    "添加字段": "Add field",
    "添加对标竞品": "Add competitor",
    "添加对标竞品监控": "Add competitor monitor",
    "添加核心 Listing 防跟卖与购物车监控": "Add core listing hijack & Buy Box monitor",
    "添加的书签会在窗口启动时无损同步至浏览器书签栏（同时完整保留你在窗口内手动收藏的书签）。": "Added bookmarks sync losslessly to the bookmarks bar on launch while preserving any bookmarks saved manually inside the profile.",
    "清理残留": "Clean leftovers",
    "清理窗口缓存": "Clear profile cache",
    "清理缓存失败": "Failed to clear cache",
    "清空 Cookie": "Clear Cookies",
    "清空店铺沙箱 Cookie": "Clear store sandbox Cookies",
    "清空搜索": "Clear search",
    "清空旧数据并完全替换": "Clear existing data and replace",
    "清除": "Clear",
    "清除全部": "Clear All",
    "清除关键词": "Clear keywords",
    "清除分组筛选": "Clear group filter",
    "清除标签筛选": "Clear tag filter",
    "源": "Source",
    "源环境没有 Cookie": "No cookies in source profile",
    "源环境（会合并到当前环境）": "Source profile (merges into current profile)",
    "源环境（会覆盖当前环境的 Cookie 与本地存储）": "Source profile (overwrites current profile's Cookies and local storage)",
    "滑动": "Swipe",
    "滚动": "Scroll",
    "滚动容器不可见：": "Scroll container is not visible: ",
    "滚动页面": "Scroll Page",
    "满额自动换出": "Auto-rotate at limit",
    "漂移": "Drift",
    "火山方舟 (豆包)": "Volcano Ark (Doubao)",
    "点击「套用定制」可进一步配置目标窗口、触发周期与执行权限级别": "Click \"Use template\" to configure target profiles, schedule, and permission level",
    "点击上方任意定制场景「套用定制」，或点击右上角「新建定制任务」自由组合动作与权限": "Click \"Use template\" on any scenario above, or click \"New custom task\" in the top right to mix actions and permissions",
    "点击上方任意平台按钮一键新建，或点击右上角「自定义新建」绑定现有窗口": "Click any platform above to create one, or click \"Custom Create\" at the top right to bind an existing profile",
    "点击上方平台按钮一键创建防关联卖家后台窗口，或点击右上角「新建 / 绑定店铺」": "Click a platform above to create an isolated Seller Central profile, or click \"New / Bind Store\" at the top right",
    "点击上方快捷场景（支持关键词自动搜索、目录深挖子链接、文章转 Markdown、AI 自由提取）或点击右上角「新建采集」": "Click a quick preset above (auto keyword search, deep link crawl, article to Markdown, AI extraction) or \"New Scrape\" at top right",
    "点击下方按钮将现有浏览器窗口勾选归入此分组，或查看全部环境。": "Click below to assign existing browser profiles to this group, or view all profiles.",
    "点击元素": "Click element",
    "点击元素 `": "Click element `",
    "点击发布 ·": "Click Publish ·",
    "点击发布/提交按钮": "Click Publish/Submit button",
    "点击发布/提交按钮 (": "Click Publish/Submit button (",
    "点击发布提交": "Click Publish/Submit",
    "点击可多选本地文件；若拖入 .txt/.md 文案将自动填入下方正文框，到点自动注入网页上传控件": "Click to select local files; dropping .txt/.md files fills the body box below and auto-uploads at the scheduled time",
    "点击右上角「录入监听线索」或通过巡检时间片捕获高意向客户评论": "Click \"Add monitored lead\" in the top right or capture high-intent comments via scheduled checks",
    "点击填写该窗口的账号与密码": "Click to enter username and password for this profile",
    "点击复制 6 位 2FA 动态码": "Click to copy 6-digit 2FA code",
    "点击复制实时 6 位 2FA 验证码${st.cred_username ?": "Click to copy live 6-digit 2FA code${st.cred_username ?",
    "点击复制当前 6 位 2FA 动态验证码": "Click to copy current 6-digit 2FA code",
    "点击复制账号：${esc(it.username)}": "Click to copy username: ${esc(it.username)}",
    "点击开启未绑代理禁开保护": "Click to block launch without a bound proxy",
    "点击开启防关联保护并锁定当前固定 IP": "Click to enable isolation protection and lock current static IP",
    "点击打开内嵌实时操控视口（可直接点击、输入、扫码）": "Click to open embedded live viewport (click, type, and scan QR codes directly)",
    "点击更换代理：127.0.0.1:10001": "Click to change proxy: 127.0.0.1:10001",
    "点击查看最近一次环境检测报告": "Click to view latest profile check report",
    "点击查看绑定窗口：${esc(winTitleTip)}": "Click to view bound profile: ${esc(winTitleTip)}",
    "点击编辑标签": "Click to edit tags",
    "点击补充 2FA 密钥或修改卖家密码": "Click to add 2FA secret or change seller password",
    "点击设置密码": "Click to set password",
    "点击调整所属分组": "Click to change group",
    "点赞": "Like",
    "爆品防跟卖与竞品情报": "Hijack protection & competitor intel",
    "版式偏好": "Layout Preference",
    "版本与软件更新": "Version & updates",
    "版本详情": "Version details",
    "物流单号 · 当前阶段": "Tracking no. · Stage",
    "状态 / 最近结果": "Status / Last result",
    "独享IP": "Dedicated IP",
    "独享代理隔离正常 (": "Dedicated proxy isolation OK (",
    "独立": "Dedicated",
    "独立代理": "Dedicated proxy",
    "独立代理出口": "Dedicated Proxy Exit",
    "独立代理出口正常（": "Dedicated proxy exit OK (",
    "独立存储域与原生硬件环境隔离对话上下文，避免多端混用触发风控验证": "Isolates session context with dedicated storage and native hardware profiles to prevent multi-device risk flags",
    "独立指纹环境起始页 · Moltskin Browser": "Isolated Fingerprint Start Page · Moltskin Browser",
    "独立沙箱 · 免频繁重登": "Isolated Sandbox · Stay Signed In",
    "独立沙箱持久化 Google 登录 Cookie，严格同步代理地区语言与时区避免频繁手机验证码拦截": "Persists Google login cookies in an isolated sandbox and strictly syncs proxy region language and timezone to avoid frequent SMS verification prompts",
    "独立环境": "Isolated profile",
    "独立隔离环境": "Isolated Profile",
    "环境 ID": "Profile ID",
    "环境 ID 无效": "Invalid profile ID",
    "环境「": "Profile \"",
    "环境不存在": "Profile does not exist",
    "环境不存在：": "Profile not found: ",
    "环境使用情况": "Profile usage",
    "环境创建后不能更换内核": "Browser kernel cannot be changed after profile creation",
    "环境同步": "Profile sync",
    "环境名称已存在": "Profile name already exists",
    "环境回收站": "Profile Trash",
    "环境扩展设置已更新，请重新启动": "Profile extension settings updated; please restart",
    "环境数量已达上限（": "Profile limit reached (",
    "环境文件未完全删除，请检查目录权限后重试。": "Profile files were not fully deleted. Check directory permissions and try again.",
    "环境未绑定代理": "No proxy bound to profile",
    "环境正在操作中，请稍后重试。": "Profile operation in progress; please try again later.",
    "环境目录已变更，请检查数据目录。": "Profile directory has changed; please check the data directory.",
    "环境目录异常": "Profile directory error",
    "环境目录异常，请检查数据目录。": "Profile directory error; please check the data directory.",
    "环境自检": "Profile Self-Check",
    "环境记录的目录与环境 ID 不匹配": "Recorded profile directory does not match profile ID",
    "环境设置已变更，请刷新后重试。": "Profile settings have changed; please refresh and try again.",
    "环境设置已更新，请重新启动": "Profile settings updated; please restart",
    "环境详情": "Profile details",
    "环境配置导入结果": "Profile import results",
    "环境：已删除": "Profile: Deleted",
    "生成 6 位 2FA 动态码 ·": "Generate 6-digit 2FA code ·",
    "生成 AI 防封稳定窗口": "Create stable anti-ban AI profile",
    "生成 AI 防封窗口": "Create anti-ban AI profile",
    "生成合规草稿并入库": "Generate compliant draft & save",
    "生成方式": "Generation mode",
    "生成自洽画像": "Generate consistent fingerprint",
    "生成防封窗口": "Create anti-ban profile",
    "生效星期": "Active days",
    "生物特征填表": "Biometric form fill",
    "用大白话写要求即可，例如：把页面上所有竞品型号、售价、评分和差评原因提取出来": "Describe what you need in plain language, e.g., Extract all competitor models, prices, ratings, and negative review reasons from the page",
    "用户发起了新指令": "User issued a new command",
    "用户取消了此次操作，请询问用户是否需要更换账号或修改内容": "User canceled this action. Ask if they want to switch accounts or edit the content.",
    "用户名": "Username",
    "用户名或密码含有无效字符": "Username or password contains invalid characters",
    "用户名或密码的百分号编码无效": "Invalid percent-encoding in username or password",
    "用户已停止操作": "Stopped by user",
    "用逗号分隔，应用到全部新环境": "Comma-separated, applied to all new profiles",
    "电商": "E-Commerce",
    "电商商品价格、评分与买家差评": "E-commerce prices, ratings & negative reviews",
    "电商商品价格、评分与差评": "Product prices, ratings, and negative reviews",
    "电商商品价格与差评": "E-commerce prices & negative reviews",
    "电商商品价格与差评采集": "Scrape e-commerce prices & negative reviews",
    "电商平台": "E-commerce platform",
    "电商轨迹": "E-commerce activity",
    "电话": "Phone",
    "画像机型": "Device model",
    "画像系统": "Profiling System",
    "画像系统模板": "OS fingerprint template",
    "画面连接已波动": "Stream connection unstable",
    "留空则使用所选分组": "Leave blank to use selected group",
    "留空则保持原密码不变": "Leave blank to keep current password",
    "留空将根据周期与目标站点自动生成描述": "Leave blank to auto-generate description from schedule and target sites",
    "留空自动按关键词或网址命名": "Leave blank to auto-name by keyword or URL",
    "留空默认访问所选平台首页推荐流；\n也可填写多个指定频道、群组或日常资讯网址，执行时依次打开并拟人滑动停留": "Leave blank to visit the selected platform's home feed;\nor enter specific channels, groups, or news URLs to open sequentially with natural scrolling and dwell time",
    "疑似 0 播限流": "Suspected 0-view throttle",
    "痛点": "Pain Points",
    "登录网址（可选）": "Login URL (optional)",
    "登录账号": "Login Account",
    "登记达人寄样": "Log creator sample",
    "登记达人寄样与挂车带货追踪": "Log creator samples & affiliate tracking",
    "白名单静态 IP 已对齐 (": "Whitelisted static IP aligned (",
    "监控商品不存在": "Monitored product not found",
    "监控条目不存在": "Monitor item not found",
    "目录页 / 列表页网址（将自动打开页面并点进里面的子链接抓取详情）": "Index / list page URL (auto-opens sub-links to scrape details)",
    "目标": "Target",
    "目标 AI 平台": "Target AI platform",
    "目标元素不可见：": "Target element is not visible: ",
    "目标元素选择器（可选，留空直接输入到窗口当前光标焦点处）": "Target selector (optional; leave blank to type at current cursor focus)",
    "目标分组": "Target group",
    "目标分组不存在": "Target group not found",
    "目标受众": "Target Audience",
    "目标售价 · 拿货+头程": "Target price · COGS + freight",
    "目标店铺窗口不存在": "Target store window not found",
    "目标指纹窗口": "Target profile",
    "目标浏览器窗口不存在": "Target browser window not found",
    "目标环境与平台": "Target profile & platform",
    "目标社媒平台": "Target social platform",
    "目标站点": "Target site",
    "目标类型无效": "Invalid target type",
    "目标输入框 CSS 选择器；已聚焦可留空": "Target input CSS selector; leave blank if already focused",
    "目标页面元素已就绪": "Target page element is ready",
    "直接把代理商（Decodo、Oxylabs、Bright Data 等）后台复制的": "Paste directly from your proxy provider dashboard (Decodo, Oxylabs, Bright Data, etc.)",
    "直接用中文描述你想从网页提取的内容，AI 自动将其整理为结构化字段。": "Describe in plain language what to extract from the page, and AI will organize it into structured fields.",
    "直接粘贴购买的代理，例如：\n美国\ncurl -U \"user-region-us-ip-48.45.79.140:YourProxyPass\" -x \"isp.decodo.com:10001\" \"https://ip.decodo.com/json?provider=IPinfo\"": "Paste your purchased proxy directly, e.g.:\nUS\ncurl -U \"user-region-us-ip-48.45.79.140:YourProxyPass\" -x \"isp.decodo.com:10001\" \"https://ip.decodo.com/json?provider=IPinfo\"",
    "直连": "Direct",
    "直连模式（不使用代理）": "Direct Mode (No Proxy)",
    "直连模式（不设置代理 / 跟随本机 IP）": "Direct mode (no proxy / use local IP)",
    "直连（跟随本机 IP）": "Direct (Use local IP)",
    "看截图": "View Screenshot",
    "看结果": "View results",
    "真机硬件指纹（防人机循环）": "Real Hardware Fingerprint (Anti-CAPTCHA Loop)",
    "知道了": "Got it",
    "矩阵总粉丝规模": "Total network followers",
    "矩阵目录": "Network directory",
    "硬件与高级": "Hardware & Advanced",
    "硬件读数受限": "Hardware telemetry restricted",
    "硬件防关联种子无效": "Invalid hardware anti-association seed",
    "确定清空该店铺窗口内的全部登录 Cookie 吗？清空后需重新登录或导入备份。": "Clear all login Cookies for this store profile? You will need to sign in again or restore a backup.",
    "确认": "Confirm",
    "确认 IP 正常再进卖家后台": "Verify Proxy IP Before Entering",
    "确认上方代理 IP 正常后再进入卖家后台，避免代理掉线暴露本机 IP": "Confirm the proxy IP above is healthy before entering Seller Central to avoid exposing your real IP",
    "确认安全打开": "Confirm safe launch",
    "确认当前代理 IP 正常前，不会向卖家后台发送任何网络请求": "No requests will be sent to Seller Central until the proxy IP is verified",
    "确认执行最终发布操作": "Confirm final publish",
    "确认操作目标浏览器窗口": "Confirm target browser profile",
    "确认清空": "Confirm clear",
    "确认覆盖": "Confirm overwrite",
    "示例：Amazon · US 北美旗舰店": "e.g., Amazon · US Flagship Store",
    "示例：套餐价格": "e.g., Pricing tiers",
    "示例：客户背调": "e.g., Prospect research",
    "示例：文章要点": "e.g., Key takeaways",
    "社媒主页": "Social profile",
    "社媒创作台": "Social Studio",
    "社媒后台": "Social dashboard",
    "社媒平台": "Social platform",
    "社媒矩阵数据概览": "Social network overview",
    "社媒素材发布": "Social post publishing",
    "社媒素材排期": "Social post schedule",
    "社媒素材排期 #": "Social Post Schedule #",
    "社媒账号数据台账": "Social account ledger",
    "社媒轨迹": "Social activity",
    "社媒达人主页与合作邮箱": "Creator profiles & collab emails",
    "社媒达人主页与合作邮箱（TikTok / IG / YT）": "Creator profiles & collab emails (TikTok / IG / YT)",
    "社媒达人主页与邮箱": "Creator profiles & emails",
    "社媒达人合作邮箱采集": "Scrape creator collab emails",
    "社媒运营工作台": "Social Ops Workspace",
    "社媒阶梯自动养号": "Tiered Social Account Warmup",
    "禁止加载图片": "Block image loading",
    "禁止加载网页图片": "Block webpage images",
    "禁止图片": "Block images",
    "禁止枚举": "Disable enumeration",
    "禁止直接贴推广短链": "Do not paste affiliate short links directly",
    "禁用非代理 UDP": "Disable non-proxied UDP",
    "禁用非代理UDP": "Disable non-proxied UDP",
    "种草": "Seeding",
    "科技与开发者社区轨迹（HN / GitHub / StackOverflow）": "Tech & developer community footprint (HN / GitHub / StackOverflow)",
    "科技创作者池（HN / GitHub / StackOverflow / Medium）": "Tech creator pool (HN / GitHub / StackOverflow / Medium)",
    "秒）": "s)",
    "积累 Cookie，暂不发帖": "Warm up cookies; no posting yet",
    "移入现有窗口": "Move to existing window",
    "移出列表": "Remove from list",
    "移出店铺": "Remove from store",
    "移动设备书签": "Mobile Bookmarks",
    "移除": "Remove",
    "移除 ${esc(t)}": "Remove ${esc(t)}",
    "移除素材": "Remove asset",
    "移除绑定": "Unbind",
    "稳态期：完成养号周期": "Steady Phase: Warm-up cycle complete",
    "稳态期：完成预热周期，账号可正常排期发布": "Steady Phase: Warm-up complete; account is ready for scheduled posting",
    "空": "Empty",
    "窗 · 省约 0 MB": "windows · ~0 MB saved",
    "窗上限": "Window limit",
    "窗口": "Window",
    "窗口 #": "Window #",
    "窗口「": "Window \"",
    "窗口不存在": "Window does not exist",
    "窗口代理": "Window proxy",
    "窗口代理（选择代理池或直连模式）": "Window proxy (choose a proxy pool or direct mode)",
    "窗口名称最多 120 个字符": "Window name must be 120 characters or fewer",
    "窗口名称（选填，留空自动命名）": "Window name (optional, auto-named if blank)",
    "窗口外框尺寸，打开后可拖动调整。": "Outer window size; drag to resize after opening.",
    "窗口就绪": "Window Ready",
    "窗口工作台工具": "Window workspace tools",
    "窗口常驻锁定": "Pin window open",
    "窗口挂载": "Window attachment",
    "窗口未开时允许后台唤醒，跑完按策略休眠/关闭": "Allow background wake when closed; sleep or close per policy when done",
    "窗口未打开，且任务未开启「窗口自动唤醒与回收」权限": "Window is closed, and \"Auto-Wake & Reclaim Window\" permission is not enabled for this task",
    "窗口环境不存在：": "Window profile not found: ",
    "窗口画面": "Window view",
    "窗口自动唤醒与回收": "Auto-wake & window recycling",
    "窗口设置分区": "Window settings section",
    "窗口预览": "Window preview",
    "窗口：": "Window: ",
    "立即执行": "Run Now",
    "立项打样中": "Sampling in progress",
    "立项状态": "Project status",
    "立项阶段": "Project stage",
    "站": "Site",
    "站内养号": "On-site warmup",
    "站内推荐流拟人刷流养号（访问": "Human-like in-feed browsing warm-up (visit ",
    "站点与代理地区对齐": "Site & Proxy Region Alignment",
    "站点区域 (": "Site region (",
    "站点授权": "Site authorization",
    "竞品记录不存在": "Competitor record not found",
    "竞品账号 Handle": "Competitor Handle",
    "端口 *": "Port *",
    "端口应为 1 至 65535 的整数": "Port must be an integer between 1 and 65535",
    "端口必须是 1–65535 的整数": "Port must be an integer between 1 and 65535",
    "第": "Line ",
    "第 ${n} 页": "Page ${n}",
    "第 1 个窗口输入的文案\n第 2 个窗口输入的文案": "Text for window 1\nText for window 2",
    "第 1 页": "Page 1",
    "第 2 页": "Page 2",
    "等": "etc.",
    "等于": "Equals",
    "等待": "Waiting",
    "等待条件 `": "Wait condition `",
    "等待页面元素 ·": "Wait for page element ·",
    "等待页面加载出指定的 CSS 选择器或文本。": "Wait for the specified CSS selector or text to load on the page.",
    "等待页面条件超时（": "Timed out waiting for page condition (",
    "筛选代理协议": "Filter by proxy protocol",
    "筛选条件：": "Filters: ",
    "筛选检测状态": "Filter by check status",
    "签名校验通过，正在安全保存窗口状态并升级至 v": "Signature verified; safely saving window state and upgrading to v",
    "简体中文": "Chinese (Simplified)",
    "简短结论 + 工程指标": "Brief summary + engineering metrics",
    "算力降智或循环验证，建议换住宅/ISP 宽带": "Model throttling or CAPTCHA loops detected; switch to residential/ISP proxy",
    "管理分组成员": "Manage group members",
    "管理窗口": "Manage windows",
    "管理首页": "Manage home",
    "类型": "Type",
    "粉丝": "Followers",
    "粉丝 / 净增": "Followers / Net gain",
    "粉丝数": "Followers",
    "粉丝规模": "Follower tier",
    "粘贴 Base32 密钥或 otpauth:// 链接": "Paste Base32 secret or otpauth:// URI",
    "粘贴代理内容": "Paste proxy details",
    "粘贴单个环境的完整导出内容": "Paste full export of a single profile",
    "粘贴卖家后台 2FA 密钥，如 JBSWY3DPEHPK3PXP": "Paste Seller Central 2FA secret, e.g. JBSWY3DPEHPK3PXP",
    "粘贴导出的 Cookie 文本（支持紫鸟 / AdsPower / Cookie-Editor 插件导出的内容）": "Paste exported Cookie text (supports Ziniao, AdsPower, and Cookie-Editor exports)",
    "粘贴购买的 IP / 自定义代理（保存窗口时自动入库并绑定）": "Paste purchased IP / custom proxy (auto-saved and bound with window)",
    "粘贴购买的 IP 内容自动填表，例如：\n美国  curl -U \"user-xxx:pass\" -x \"isp.decodo.com:10001\" \"https://ip.decodo.com/json?provider=IPinfo\"": "Paste purchased IP details to auto-fill, e.g.:\nUS  curl -U \"user-xxx:pass\" -x \"isp.decodo.com:10001\" \"https://ip.decodo.com/json?provider=IPinfo\"",
    "粘贴购买的 IP 内容，例如：\n美国\ncurl -U \"user-region-us-ip-48.45.79.140:YourProxyPass\" -x \"isp.decodo.com:10001\" \"https://ip.decodo.com/json?provider=IPinfo\"": "Paste purchased IP details, e.g.:\nUS\ncurl -U \"user-region-us-ip-48.45.79.140:YourProxyPass\" -x \"isp.decodo.com:10001\" \"https://ip.decodo.com/json?provider=IPinfo\"",
    "粘贴需要逐字输入的帖子文案、简介或验证码…": "Paste post copy, bio, or verification code to type character by character…",
    "精度(米)": "Accuracy (m)",
    "精度（米，可选）": "Accuracy (m, optional)",
    "精细调节窗口指纹": "Fine-tune window fingerprint",
    "系统": "System",
    "系统 / UA": "OS / UA",
    "系统平台": "OS Platform",
    "系统版本": "OS version",
    "系统版本（可选）": "OS version (optional)",
    "系统直连": "System Direct",
    "系统直连网络": "System Direct Network",
    "系统网络 · JP · 103.76.86.13": "System network · JP · 103.76.86.13",
    "系统网络（当前出口：103.76.86.13 · JP · Asia/Tokyo）": "System network (current exit: 103.76.86.13 · JP · Asia/Tokyo)",
    "系统网络（跟随当前出口国家与公网 IP）": "System Net (Follow current exit country & public IP)",
    "系统网络：跟随当前出口国家与公网 IP": "System Net: Follow current exit country & public IP",
    "系统调度": "System Scheduler",
    "系统预置模版不可删除": "System preset templates cannot be deleted",
    "系统预置模版不可直接覆盖，请新建自定义模版": "System preset templates cannot be overwritten; create a new custom template instead",
    "素材": "Assets",
    "素材 ID 无效": "Invalid asset ID",
    "素材上传失败": "Asset upload failed",
    "素材文件不存在": "Asset file not found",
    "紧急履约 / 绩效告警": "Urgent Fulfillment / Health Alert",
    "累计发帖": "Total Posts",
    "累计带货 GMV ($)": "Cumulative GMV ($)",
    "累计无损换出": "Cumulative lossless swaps",
    "纬度": "Latitude",
    "纬度 (-90 ~ 90)": "Latitude (-90 to 90)",
    "纬度 / 经度": "Lat / Lon",
    "纯净无篡改硬件指纹配合代理出口隔离，保障深度检索长周期在线免重登": "Clean, untampered hardware fingerprints with isolated proxy exits keep deep-research sessions signed in long-term",
    "纯净真机稳态（零噪点防降智）": "Pure native steady-state (zero noise, anti-degradation)",
    "纯净真机（防降智）": "Clean Hardware (Anti-Throttle)",
    "纯文本": "Plain Text",
    "纳管社媒环境": "Managed social profiles",
    "纵向平铺": "Tile vertically",
    "纽约": "New York",
    "线索已识别入库并自动生成建议回复": "Lead captured and suggested reply generated",
    "经度": "Longitude",
    "经度 (-180 ~ 180)": "Longitude (-180 to 180)",
    "绑定代理": "Bind Proxy",
    "绑定代理 IP": "Bind Proxy IP",
    "绑定侦察窗口": "Bind recon window",
    "绑定养号模版（若窗口已有进行中的养号计划将直接按原计划推进）": "Bind warmup template (existing active plan on this window will continue)",
    "绑定固定代理 IP（推荐）": "Bind static proxy IP (recommended)",
    "绑定并开启防关联保护": "Bind & enable anti-association protection",
    "绑定独立代理后可开启「锁定 IP」，防止代理掉线直连裸奔": "After binding a dedicated proxy, enable \"Lock IP\" to prevent direct IP leaks if the proxy drops",
    "绑定独立住宅或 ISP 代理": "Bind dedicated residential or ISP proxy",
    "绑定独立住宅或机房代理可隔离多窗口出口 IP，并自动对齐目标地区时区与语言": "Bind a dedicated residential or datacenter proxy to isolate exit IPs and auto-sync target timezone and language",
    "绑定的代理不存在": "Bound proxy does not exist",
    "绑定的窗口已被删除": "Bound window has been deleted",
    "绑定社媒账号与 2FA 动态口令": "Bind social account & 2FA TOTP secret",
    "绑定窗口（可选）": "Bind window (optional)",
    "绑定纯净静态代理 IP（强烈建议）": "Bind clean static proxy IP (strongly recommended)",
    "结果": "Results",
    "结果实时推送 Webhook 网址（选填，如飞书/企微/Zapier）": "Result webhook URL (optional, e.g. Feishu / WeCom / Zapier)",
    "结果记录不存在": "Result record not found",
    "结果通知 Webhook（选填）": "Result webhook (optional)",
    "统计中…": "Calculating…",
    "继续": "Continue",
    "编辑卖家账号与 2FA": "Edit seller account & 2FA",
    "编辑卖家账号与 2FA 密钥": "Edit seller account & 2FA secret",
    "编辑定制化定时任务": "Edit custom scheduled task",
    "编辑定时发帖": "Edit scheduled post",
    "编辑店铺站点、主子账号与打开前测 IP 开关": "Edit store site, primary/sub-account, and pre-launch IP check",
    "编辑店铺配置": "Edit store settings",
    "编辑模版": "Edit template",
    "编辑窗口与指纹参数": "Edit window & fingerprint settings",
    "编辑自定义养号模版": "Edit custom warmup template",
    "编辑跨境店铺配置": "Edit cross-border store settings",
    "缺少会话或确认标识": "Missing session or confirmation ID",
    "缺少控制动作": "Missing control action",
    "缺少来源 URL": "Missing source URL",
    "缺少标签页 ID": "Missing tab ID",
    "缺点": "Cons",
    "网址或搜索关键词": "URL or search query",
    "网址跳转": "URL redirect",
    "网址：": "URL: ",
    "网格平铺": "Tile in grid",
    "网络正常": "Network OK",
    "网络类型 / 运营商": "Network type / ISP",
    "网络类型（宽带 / 机房）": "Network Type (ISP / Datacenter)",
    "网络类型（防降智 / 防秒封）": "Network Type (Anti-Throttle / Anti-Ban)",
    "网络请求": "Network Requests",
    "网络通信正常（绑定住宅/ISP 代理可降低人机验证与降智概率）": "Network connection OK (binding a residential/ISP proxy reduces CAPTCHAs and throttling)",
    "网页列表 / 排行榜 / 表格": "Lists / Leaderboards / Tables",
    "网页列表 / 排行榜 / 表格提取": "Web Lists / Rankings / Tables",
    "网页列表 / 排行榜 / 表格整页提取": "Full-page list / leaderboard / table extraction",
    "网页图片": "Webpage images",
    "网页正文：": "Page Content: ",
    "网页访问与内容读取": "Web browsing & content extraction",
    "网页读取的 screen、devicePixelRatio 和 device-width 媒体查询会保持一致。": "screen, devicePixelRatio, and device-width media queries remain consistent to webpages.",
    "网页采集任务列表": "Web scraping task list",
    "置顶": "Pin",
    "置顶状态更新失败": "Failed to update pin status",
    "美东 19:00–22:00": "EST 19:00–22:00",
    "美元汇率 (USD/CNY)": "USD/CNY rate",
    "美区原生": "US Native",
    "美国静态 ISP · 48.45.79.140": "US Static ISP · 48.45.79.140",
    "群控广播动作（支持独立剪贴板逐窗口差异化仿真输入）": "Sync broadcast action (per-window clipboard & human-like typing)",
    "联动平台预置模版或自定义养号模版每日推进成熟天数，随机分钟抖动防机械整点风控": "Advances maturity daily via built-in or custom warmup templates, with random minute jitter to avoid on-the-hour detection",
    "自动": "Auto",
    "自动休眠省内存（保留标签页）": "Auto-sleep to save RAM (keep tabs)",
    "自动保存标签页与 Cookie 并休眠省内存": "Auto-save tabs & Cookies, then sleep to save RAM",
    "自动刷新验证码 · 导入 Cookie 免密": "Auto-refresh 2FA codes · Passwordless Cookie import",
    "自动匹配 OS、UA、显卡 ANGLE 后端、屏幕尺寸、CPU/内存、微噪声、代理定位与 WebRTC IP。": "Auto-matches OS, UA, GPU ANGLE backend, screen size, CPU/RAM, micro-noise, proxy geolocation, and WebRTC IP.",
    "自动回收与时间片策略": "Auto-recycle & time-slicing policy",
    "自动填入登录信息（": "Auto-fill login credentials (",
    "自动填表完成：": "Auto-fill complete: ",
    "自动定位使用代理出口坐标。缺少出口坐标时，窗口和自检都将阻止网站读取位置。": "Auto-location uses proxy exit coordinates. Without them, websites are blocked from reading location.",
    "自动拟人输入内容(选填)": "Auto human-like input (optional)",
    "自动提取目录页、搜索结果页或表格里的条目名称、子链接与价格列表。": "Automatically extract item names, sub-links, and price lists from directory, search results, or table pages.",
    "自动提示 AWS / Vultr 等机房 IP": "Auto-flags AWS, Vultr, and other datacenter IPs",
    "自动校验 CRX3 签名与 Manifest 并解压至本地，各窗口扩展缓存与钱包数据彼此物理隔离": "Verifies CRX3 signature & Manifest and unpacks locally; extension cache and wallet data are isolated per window",
    "自动模式 · 仅最终发布前确认": "Auto mode · Confirm before publishing",
    "自动模式：开窗与写草稿自动执行，仅在最终发布前请你确认。": "Auto mode: opens window and drafts automatically, asking only before final publish.",
    "自动深挖页面内所有邮箱与电话": "Auto-extract all emails & phones on page",
    "自动点击选择器(选填)": "Auto-click selector (optional)",
    "自动点进前 10 条详情页深挖": "Auto-open top 10 detail pages",
    "自动点进前 3 条详情页深挖": "Auto-open top 3 detail pages",
    "自动点进前 5 条详情页深挖（推荐）": "Auto-open top 5 detail pages (recommended)",
    "自动腾挪 0 次": "0 auto-swaps",
    "自动访问高权重日常站点并执行拟人阅读停留与惯性滚动，为新社媒环境积累自然的本地 Cookie 与浏览记录。": "Visits high-authority everyday sites with human-like dwell time and inertial scrolling to build natural local Cookies and history.",
    "自动识别家庭宽带 / 机房 IP": "Auto-detect residential / datacenter IP",
    "自动识别当前登录页的用户名框、密码框、2FA 验证码框，并以拟人击键节奏填入该环境已托管的账密与实时 6 位 2FA 验证码。": "Automatically detects username, password, and 2FA fields on the login page and fills managed credentials and live 6-digit 2FA codes with human-like typing.",
    "自定义": "Custom",
    "自定义 UA 与平台画像系统不一致": "Custom UA does not match platform OS profile",
    "自定义代理": "Custom proxy",
    "自定义代理协议": "Custom proxy protocol",
    "自定义代理端口须在 1–65535 之间": "Custom proxy port must be between 1 and 65535",
    "自定义养号": "Custom Warm-Up",
    "自定义兼容接口": "Custom compatible endpoint",
    "自定义动作流": "Custom action flow",
    "自定义启动网址必须是列表。": "Custom startup URLs must be a list.",
    "自定义启动网址最多支持 10 个标签页。": "Custom startup URLs support up to 10 tabs.",
    "自定义启动网址（每行一个 http:// 或 https://，最多 10 个）": "Custom startup URLs (one http:// or https:// URL per line, up to 10)",
    "自定义启动网址（每行一个）": "Custom startup URLs (one per line)",
    "自定义启动页模式请至少填写一个网址": "Enter at least one URL for custom startup pages mode",
    "自定义多时段 · 支持交互授权": "Custom time slots · Interactive auth supported",
    "自定义多步网页任务": "Custom multi-step web task",
    "自定义多步网页动作流": "Custom multi-step web action flow",
    "自定义字段提取": "Custom field extraction",
    "自定义定位": "Custom location",
    "自定义定位模式必须同时填写纬度和经度": "Custom geolocation mode requires both latitude and longitude",
    "自定义定位模式必须填写经度和纬度": "Custom geolocation mode requires longitude and latitude",
    "自定义平台": "Custom platform",
    "自定义所属平台、目标访问网址列表、养号周期天数、冷启动禁发帖与拟人滑动轮数": "Customize platform, target URLs, warmup duration, cold-start post lock, and human-like scroll rounds",
    "自定义模型 ID…": "Custom Model ID…",
    "自定义模型名称（Model ID）": "Custom Model ID",
    "自定义模版": "Custom template",
    "自定义模版不存在": "Custom template not found",
    "自定义预热网址列表": "Custom warmup URL list",
    "自定义预热网址（每行一个 http:// 或 https://）": "Custom warm-up URLs (one http:// or https:// URL per line)",
    "自洽硬件指纹与 2FA 托管": "Consistent hardware fingerprint & 2FA custody",
    "自然晨光、克制留白": "Natural morning light, clean whitespace",
    "自然语言": "Natural language",
    "色深": "Color Depth",
    "芝加哥": "Chicago",
    "若 click_selector 是点击最终发布/提交按钮，必须传 publish_or_submit": "If click_selector targets the final Publish/Submit button, publish_or_submit must be passed",
    "英文站内警告信正文（可直接用买家号发送给跟卖店铺）": "English warning message body (ready to send to hijackers via buyer account)",
    "英语（美国）": "English (US)",
    "英语（英国）": "English (UK)",
    "草稿": "Draft",
    "草稿内容（可直接微调）": "Draft Content (editable)",
    "莫斯科": "Moscow",
    "获取目标窗口当前实时的 6 位 2FA 动态验证码及剩余有效秒数。": "Get the live 6-digit 2FA code and remaining valid seconds for the target window.",
    "薄利需控投流": "Thin margin; cap ad spend",
    "薪资/预算": "Salary / Budget",
    "行业文章转存 Markdown": "Save articles as Markdown",
    "行的 Netscape Cookie 标志无效": " has invalid Netscape cookie flags",
    "行的 Netscape Cookie 格式无效": " has invalid Netscape cookie format",
    "被控窗口（Followers · 勾选参与同步或群控广播的运行中窗口）": "Followers (select running windows to join sync or broadcast)",
    "要仿真敲入的文本内容": "Text to simulate typing",
    "要同时打开的多个窗口 profile_id 列表": "List of window profile_id values to open simultaneously",
    "要抓取的网页链接（每行 1 个，支持 {1..5} 自动翻页）": "URLs to scrape (one per line, supports {1..5} pagination)",
    "要抓取的网页链接（每行 1 个，支持填单页或多页）": "URLs to scrape (one per line, single or multiple pages)",
    "要提取什么内容": "What to extract",
    "要逐字输入的正文内容": "Text content to type character by character",
    "覆盖 0 / 12 窗": "Covers 0 / 12 windows",
    "覆盖 WEBGL_debug_renderer_info 读取的厂商和型号；Windows 预设同时稳定 WebGL 参数与扩展列表。": "Overrides vendor and renderer reported by WEBGL_debug_renderer_info; Windows presets also stabilize WebGL parameters and extensions.",
    "覆盖同步": "Overwrite sync",
    "观看同领域长视频与 Shorts 信息流，沉淀真实观看历史与受众画像": "Watch niche long-form videos and Shorts feeds to build authentic watch history and audience signals",
    "规则": "Rules",
    "视觉基调": "Visual Tone",
    "视频": "Video",
    "视频 / 图片与文案素材（支持拖拽直传或 Claude Code / Codex MCP 自动推入）": "Video, image & copy assets (drag & drop or push via Claude Code / Codex MCP)",
    "解析上传中…": "Parsing & uploading…",
    "解锁发帖": "Unlock Posting",
    "触发方式": "Trigger",
    "触发方式无效": "Invalid trigger mode",
    "触发时间（含随机防风控抖动）": "Trigger time (with anti-detection jitter)",
    "计划发布时间": "Scheduled publish time",
    "订单号 / ASIN": "Order ID / ASIN",
    "记录不存在": "Record not found",
    "记录对方跑出自然流的开头 Hook 或选题卖点…": "Note the opening Hook or topic angle driving organic traffic…",
    "论坛 / 评论区舆情与痛点": "Forum / comment sentiment & pain points",
    "论坛 / 评论区舆情槽点与求购原话": "Forum / comment pain points & buying requests",
    "论坛 / 评论区舆情痛点": "Forum / comment pain points",
    "设为 0 表示不启用冷启动发帖锁": "Set to 0 to disable cold-start post lock",
    "设为默认": "Set Default",
    "访问": "Visit",
    "访问目标网址（选填，每行一个 https://）": "Target URLs (optional, one https:// per line)",
    "访问过于频繁": "Too many requests",
    "访问页面": "Visit Page",
    "评分": "Rating",
    "评论": "Comments",
    "评论 / 私信原文（系统自动识别高意向询盘与负面客诉并生成回复建议）": "Comment / DM text (auto-detects high-intent leads & negative feedback and suggests replies)",
    "评论数": "Comments",
    "词": "Words",
    "试试其他关键词，或清除当前筛选条件。": "Try different keywords or clear current filters.",
    "试试其他地址或关键词，或清除当前筛选条件": "Try a different address or keyword, or clear current filters",
    "询盘": "Inquiries",
    "该平台尚未配置 2FA 密钥": "2FA secret not configured for this platform",
    "该接口需要填写有效的": "This endpoint requires a valid ",
    "该浏览器窗口未运行或暂无法截图": "Browser window is not running or cannot take a screenshot right now",
    "该环境尚未保存账号、密码或 2FA 密钥": "No username, password, or 2FA secret saved for this profile",
    "该环境尚未启动，请先启动环境": "Profile is not running; please launch it first",
    "该环境未在运行": "Profile is not running",
    "该环境正在启动或运行": "Profile is starting or running",
    "该环境正在运行": "Profile is currently running",
    "该环境还没有 Cookie": "No Cookies in this profile yet",
    "该监控条目未配置商品 URL，请先补充前台商品链接": "No product URL configured for this monitor item; add a storefront product link first",
    "该确认请求已过期或已处理": "This confirmation request has expired or was already handled",
    "该窗口尚未在「社媒与账号」中保存用户名、密码或 2FA 密钥": "No username, password, or 2FA secret saved for this window under \"Social & Accounts\"",
    "该窗口尚未打开，请先打开窗口或切换到「输入网址抓取」": "Window is not open; open it first or switch to \"Fetch by URL\"",
    "该窗口尚未纳管为跨境店铺": "This window is not managed as a cross-border store",
    "该窗口已开启跨境店铺防关联保护，禁止用于网页采集": "Cross-border store anti-association protection is enabled on this window; web scraping is disabled",
    "该窗口当前不可自动休眠：": "This window cannot auto-sleep right now: ",
    "该窗口未配置 2FA 密钥": "2FA secret not configured for this window",
    "语音识别失败": "Speech recognition failed",
    "请使用单行可打印 ASCII 字符，移除换行、制表符或非英文字符。": "Use single-line printable ASCII only; remove line breaks, tabs, or non-ASCII characters.",
    "请先为该凭证绑定浏览器窗口，或选择目标运行中窗口": "Bind a browser window to this credential first, or select a running target window",
    "请先保存环境，再按代理出口对齐时区和语言。": "Save the profile first before syncing timezone and language to the proxy exit.",
    "请先修复拦截项": "Fix blocking items first",
    "请先修复阻断项": "Fix blockers first",
    "请先停止当前回复，再切换对话。": "Stop the current response before switching conversations.",
    "请先停止当前回复，再删除对话。": "Stop the current response before deleting this conversation.",
    "请先停止当前回复，再新建对话。": "Stop the current response before starting a new conversation.",
    "请先关闭": "Please close ",
    "请先关闭使用此代理的浏览器窗口": "Please close browser windows using this proxy first",
    "请先关闭环境": "Close the profile first",
    "请先关闭环境再": "Close the profile before ",
    "请先关闭环境再修改内核设置": "Close the profile before modifying kernel settings",
    "请先关闭环境再修改扩展": "Close the profile before modifying extensions",
    "请先关闭环境再运行自检": "Close the profile before running diagnostics",
    "请先关闭环境再重新生成画像": "Close the profile before regenerating the fingerprint",
    "请先关闭该店铺浏览器窗口后再换绑独享代理": "Close this store's browser window before rebinding its dedicated proxy",
    "请先关闭该浏览器窗口再修改代理": "Close this browser window before changing the proxy",
    "请先创建一个浏览器窗口": "Create a browser profile first",
    "请先创建跨境店铺窗口": "Please create a cross-border store profile first",
    "请先勾选至少一个内置平台": "Select at least one built-in platform first",
    "请先勾选要转入社媒建联池的采集结果": "Select scraped results to move to the social outreach pool first",
    "请先勾选要转去跟进的记录": "Select records to follow up on first",
    "请先启动该窗口": "Launch this window first",
    "请先启动该窗口后再打开内嵌操控": "Launch this window before opening embedded controls",
    "请先在目标浏览器窗口内点击要输入的文本框（或指定下方选择器），系统将按真人击键停留与双字母组节奏逐字敲入。": "Click the target input field in the browser window (or specify a selector below) to type character by character with human-like keystroke timing.",
    "请先填写": "Please enter ",
    "请先填写以 http:// 或 https:// 开头的接口地址（Base URL）": "Enter a Base URL starting with http:// or https:// first",
    "请先拖入或选择至少 1 个视频、图片或文案文件": "Drop or select at least 1 video, image, or copy file first",
    "请先粘贴 Base32 2FA 密钥或 otpauth:// 链接": "Please paste a Base32 2FA secret or otpauth:// URI first",
    "请先粘贴 JSON 或 Netscape 格式的店铺 Cookie": "Paste store Cookies in JSON or Netscape format first",
    "请先粘贴代理内容": "Paste proxy details first",
    "请先粘贴代理内容或 curl 命令": "Paste proxy details or a curl command first",
    "请先粘贴代理内容或填写主机与端口": "Paste proxy details or enter host and port first",
    "请先粘贴代理或填写主机与端口": "Paste proxy details or enter host and port first",
    "请先粘贴代理配置串或选择已有代理": "Paste a proxy config string or select an existing proxy first",
    "请先解绑使用此代理的环境。回收站内的环境可先恢复后解绑。": "Unbind profiles using this proxy first. Profiles in Trash can be restored before unbinding.",
    "请先解绑正在使用它的浏览器环境。": "Unbind the browser profile currently using it first.",
    "请先输入新分组名称": "Enter a new group name first",
    "请先选择一个代理。": "Select a proxy first.",
    "请先选择一个浏览器窗口": "Select a browser window first",
    "请先选择一个运行中的窗口": "Select a running window first",
    "请先选择代理池节点，或在输入框粘贴代理串": "Select a proxy pool node or paste a proxy string first",
    "请先选择或填写模型名称": "Select or enter a model name first",
    "请先选择目标店铺": "Select a target store first",
    "请先选择目标跨境店铺窗口": "Select a target cross-border store window first",
    "请先选择要导出备份的店铺": "Select a store to export backup first",
    "请再打开至少 1 个窗口作为被控端。": "Please open at least 1 more profile as a controlled window.",
    "请分批导入，每次最多 500 条": "Please import in batches of up to 500 entries",
    "请勾选本次要操作的浏览器账号窗口：": "Select the browser account windows for this action:",
    "请启用 JavaScript 查看窗口网络与环境参数。": "Please enable JavaScript to view profile network and environment parameters.",
    "请在系统或浏览器中允许麦克风权限": "Allow microphone access in your system or browser settings",
    "请填写 AI 智能体定时指令内容": "Enter the AI agent scheduled prompt",
    "请填写 ASIN / SKU 编号与商品标题": "Enter the ASIN / SKU and product title",
    "请填写书签名称": "Enter a bookmark name",
    "请填写书签名称和网址": "Enter a bookmark name and URL",
    "请填写代理主机和端口": "Enter the proxy host and port",
    "请填写任务名称": "Enter a task name",
    "请填写你想让 AI 提取的内容要求": "Specify what you want the AI to extract",
    "请填写客诉、买家站内信或差评内容": "Enter the customer complaint, buyer message, or negative review",
    "请填写带货达人账号与寄样商品名称/SKU": "Enter the creator account and sample product name/SKU",
    "请填写排期任务标题": "Enter a scheduled task title",
    "请填写窗口名称": "Enter a window name",
    "请填写竞品账号 Handle（如 @brand_global）": "Enter the competitor handle (e.g., @brand_global)",
    "请填写自定义养号模版名称": "Enter a custom warm-up template name",
    "请填写自定义模型名称（Model ID）": "Enter a custom Model ID",
    "请填写选品名称或 SKU 编号": "Enter a product name or SKU",
    "请完善定制任务参数": "Complete the custom task parameters",
    "请完成安全验证": "Complete the security verification",
    "请手动选中命令复制": "Select the command manually to copy",
    "请提供 file_path 或 data_base64": "Provide file_path or data_base64",
    "请每行填写一条要分发的差异化文案": "Enter one text variant per line to distribute",
    "请求体分块格式无效": "Invalid chunked request body format",
    "请求体提前结束": "Request body ended prematurely",
    "请求体长度无效": "Invalid request body length",
    "请求体须为 JSON 对象": "Request body must be a JSON object",
    "请求未提供": "Request not provided",
    "请求用户选择目标账号窗口": "Prompt user to select a target account window",
    "请确认该浏览器窗口仍在运行后重试": "Make sure this browser window is still running and try again",
    "请移除首尾空格，或清空以使用默认值。": "Remove leading or trailing spaces, or leave empty to use the default.",
    "请粘贴书签内容": "Paste bookmark content",
    "请粘贴代理配置串或选择已有独享代理": "Paste a proxy config string or select an existing dedicated proxy",
    "请粘贴或输入代理内容": "Paste or enter proxy details",
    "请至少勾选 1 个目标分组或窗口": "Select at least 1 target group or window",
    "请至少勾选 1 个目标窗口": "Select at least 1 target window",
    "请至少勾选 1 个窗口": "Select at least 1 window",
    "请至少勾选一天生效星期": "Select at least one active day of the week",
    "请至少填写 1 个搜索关键词": "Enter at least 1 search keyword",
    "请至少填写 1 个目标网址": "Enter at least 1 target URL",
    "请至少填写 1 个要抓取的网页链接": "Enter at least 1 webpage URL to scrape",
    "请至少填写一个预热网址": "Enter at least one warm-up URL",
    "请至少提供 1 个本地素材文件": "Provide at least 1 local media file",
    "请至少提供 1 条待排期的视频或图文素材": "Provide at least 1 video or image/text asset to schedule",
    "请至少选择 1 个正在运行的被控窗口": "Select at least 1 running controlled window",
    "请至少选择 1 个环境": "Select at least 1 profile",
    "请输入 1 至 3 段数字，每段 1 至 5 位，以英文句点分隔。": "Enter 1 to 3 numeric segments of 1 to 5 digits each, separated by dots.",
    "请输入 IP 地址或 ASCII 域名": "Enter an IP address or ASCII domain",
    "请输入公网 IPv4 或 IPv6 单播地址。": "Enter a public IPv4 or IPv6 unicast address.",
    "请输入对话指令": "Enter a prompt",
    "请输入对话标题": "Enter chat title",
    "请输入文案内容": "Enter post copy",
    "请输入有效的网址": "Enter a valid URL",
    "请输入要同步打开的网址": "Enter URL to open across windows",
    "请输入要敲入的内容": "Enter text to type",
    "请选择 .crx 或 .zip 格式的 Chromium 扩展包": "Select a .crx or .zip Chromium extension package",
    "请选择文件或粘贴 Cookie 内容": "Choose a file or paste Cookie data",
    "请选择要加入阶梯养号剧本的窗口": "Select windows to add to the tiered warm-up script",
    "请选择要读取的窗口，profile_ids 须为非空窗口 ID 列表。": "Select windows to read; profile_ids must be a non-empty list of window IDs.",
    "请重试": "Please try again",
    "读取 HTTP 头部超时": "Timed out reading HTTP headers",
    "读取单窗页面标题、URL、正文和交互元素。若字段未出现且 next_text_offset 非空，传回同一 target_id 和该偏移续读，并核对 URL 是否仍是同一页面。偏移为空且没有证据时应报告未读到。": "Read a single window's page title, URL, body text, and interactive elements. If a field is missing and next_text_offset is non-empty, pass back the same target_id and offset to continue reading, and verify the URL is still on the same page. If the offset is empty and no evidence is found, report that it could not be read.",
    "读取失败": "Failed to read",
    "读取指定浏览器窗口的独立持久记忆（包括该账号的人设定位 persona、标准作业流程 sop_playbook、记忆事实库 facts、上次访问网址及最近操作历史 recent）。": "Read the isolated persistent memory of the specified browser window (including the account's persona, sop_playbook, facts, last visited URL, and recent action history).",
    "读取文件失败": "Failed to read file",
    "读取窗口列表": "Loading window list",
    "读取窗口独立记忆 ·": "Read Window Isolated Memory ·",
    "读取页面结构": "Read Page Structure",
    "调整上限": "Adjust limit",
    "调用失败：": "Invocation failed: ",
    "调用托管凭证自动填入账号登录态/2FA": "Use managed credentials to auto-fill account login / 2FA",
    "调节中控宽度（左右方向键调节，双击恢复默认）": "Resize controller width (Arrow keys to adjust, double-click to reset)",
    "负面客诉预警": "Negative review alert",
    "账号 / 绑定环境": "Account / Profile",
    "账号 / 邮箱": "Account / Email",
    "账号 Handle": "Account Handle",
    "账号托管": "Account Custody",
    "账号权限属性": "Account Role & Permissions",
    "账号看板、定时发帖日历、自动养号与竞品监听": "Account dashboard, post scheduler, auto warm-up, and competitor monitoring",
    "账号窗口": "Account Window",
    "账号角色保护": "Account Role Protection",
    "账密": "Credentials",
    "账密/2FA": "Credentials / 2FA",
    "资金回报率 (采购 ROI)": "Capital ROI (Sourcing ROI)",
    "起始天数": "Start day",
    "起始序号": "Starting index",
    "超时或无法连接": "Timed out or unreachable",
    "超时或无法连接代理服务器": "Timed out or unable to connect to proxy server",
    "跑完休眠省内存": "Sleep After Run",
    "跑完自动休眠": "Auto-sleep on completion",
    "跟卖驱赶警告信 (Cease & Desist) 与 Test Buy 取证指引": "Hijacker Cease & Desist letter & Test Buy evidence guide",
    "跟进状态": "Follow-up Status",
    "跟随代理": "Follow proxy",
    "跟随内核默认": "Follow engine default",
    "跟随本机原生系统（高风控推荐）": "Match host OS (recommended for high-risk sites)",
    "跟随本机架构": "Match host architecture",
    "跟随本机系统": "Match host OS",
    "跟随本机默认 ·": "Match host default ·",
    "跨区提醒": "Cross-region alert",
    "跨境品牌店铺": "Cross-Border Brand Store",
    "跨境店铺防关联环境列表": "E-commerce anti-association profiles",
    "跨境电商": "E-Commerce",
    "跨境电商工作台": "E-Commerce Workspace",
    "跨系统兼容模拟（底层光栅化与字体度量仍受宿主系统影响，高风控平台建议使用同系统原生画像）": "Cross-OS compatibility emulation (low-level rasterization and font metrics remain affected by the host OS; same-OS native fingerprints are recommended for high-risk platforms)",
    "跨系统兼容模拟（高风控建议选跟随本机原生系统）": "Cross-OS emulation (match host OS for high-risk sites)",
    "跳到主要内容": "Skip to main content",
    "跳转到页码": "Go to page",
    "转MD": "To MD",
    "转去社媒跟进": "Follow up on social",
    "轮惯性滚动浏览": " rounds of inertial scroll browsing",
    "较慢": "Slower",
    "辅助邮箱、恢复提示等": "Recovery email, backup hints, etc.",
    "输入": "Input",
    "输入 Token": "Input Tokens",
    "输入与按键": "Typing & Keystrokes",
    "输入前是否清空原内容": "Clear existing content before typing",
    "输入卖家后台登录密码": "Enter Seller Central password",
    "输入发帖正文、#标签 或直接把 .txt 文案文件拖进上方区域自动读取…": "Enter post text, #hashtags, or drop a .txt file above to load…",
    "输入完毕后自动按回车提交": "Press Enter after typing to submit",
    "输入密码或点击右侧生成": "Enter password or click generate",
    "输入或粘贴要发送到当前焦点输入框的文本（支持中文、密码、验证码）：": "Enter or paste text to send to the focused input (supports Unicode, passwords, codes):",
    "输入指令": "Enter prompt",
    "输入新分组名称（例如：TikTok美区矩阵）": "Enter group name (e.g., TikTok US Matrix)",
    "输入新标签按回车添加，多个可用逗号分隔": "Type a tag and press Enter (comma-separate for multiple)",
    "输入框": "Input Field",
    "输入框不可见：": "Input field not visible: ",
    "输入框选择器(选填)": "Input selector (optional)",
    "输入目标 CSS 选择器": "Enter target CSS selector",
    "输入网址或搜索词，按 Enter 访问…": "Search or enter a URL, press Enter…",
    "输入网址（如 https://x.com/home）一键在全部勾选窗口同步打开": "Enter a URL (e.g., https://x.com/home) to open in all selected windows",
    "输入网址（如 pixelscan.net）或搜索关键词，按回车直达…": "Enter a URL (e.g., pixelscan.net) or search keyword and press Enter…",
    "输出 Token": "Output Tokens",
    "达上限优先休眠最久未操作窗": "Auto-sleep least recently active window at limit",
    "达人": "Creator",
    "达人寄样履约": "Creator Sample Fulfillment",
    "达人寄样记录不存在": "Creator sample record not found",
    "达人账号": "Creator Account",
    "达人账号 Handle": "Creator Handle",
    "过人机验证 · 同宿主画像": "CAPTCHA Pass · Same-Host Fingerprint",
    "运营子账号（日常高频操作）": "Operator Sub-account (Daily Ops)",
    "运营子账号（日常高频）": "Operator Sub-account (Daily)",
    "运营红线": "Compliance Guardrails",
    "运行 Cookie Robot 养号 ·": "Run Cookie Robot Warm-up ·",
    "运行 · 0 待跑排期": "Active · 0 queued",
    "运行中 0": "Running 0",
    "运行中 · 待执行": "Active · Pending",
    "运行中·重启生效": "Running · Restart required",
    "运行中的环境不能修改指纹": "Cannot modify fingerprint while profile is running",
    "运行中（约 20 秒）…": "Running (~20s)…",
    "运行平台": "Platform",
    "运行本地预览": "Run local preview",
    "运行系统": "Operating System",
    "近": "Last ",
    "近 7 天": "Last 7 days",
    "近期光标交互": "Recent cursor interactions",
    "近期内容自然推荐分发正常，未见 0 播限流特征": "Recent organic distribution is normal with no signs of 0-view throttling",
    "近期爆款异动": "Trending Movers",
    "近期高热选题 / 爆款标题摘录（可选）": "Trending topics / viral titles (optional)",
    "返回内容非 JSON (": "Response is not JSON (",
    "返回列表": "Back to list",
    "返回我的店铺": "Back to My Stores",
    "还有": "Remaining ",
    "还有后续正文": "More content follows",
    "还没有共享书签，添加后所有新打开窗口的书签栏会自动展示。": "No shared bookmarks yet. Added bookmarks will appear in the bookmarks bar of all newly opened profiles.",
    "还没有创建分组": "No groups created yet",
    "还没有创建浏览器窗口": "No browser windows yet",
    "还没有扩展，先去「扩展中心」上传": "No extensions yet — upload one in Extension Center first",
    "还没有浏览器环境": "No browser profiles yet",
    "这些设置仅用于本地测试页的 UA-CH 读数。常规网页仍使用实际运行环境，操作系统和 CPU 指令集均由本机提供。": "These settings only affect UA-CH values on local test pages. Regular sites use the actual runtime environment, with OS and CPU ISA provided by the host.",
    "这份预览已失效，请重新生成配置。": "This preview has expired; please regenerate the config.",
    "进程与当前环境不匹配，未发送关闭信号": "Process does not match current profile; close signal not sent",
    "进程已退出": "Process exited",
    "进程退出码": "Process exit code",
    "进行中": "In Progress",
    "连接": "Connect",
    "连接 SOCKS5 代理失败：": "Failed to connect to SOCKS5 proxy: ",
    "连接上游代理失败：": "Failed to connect to upstream proxy: ",
    "连接不可用": "Connection unavailable",
    "连接中…": "Connecting…",
    "连接在完整 HTTP 头部到达前关闭": "Connection closed before complete HTTP headers arrived",
    "连接失败": "Connection failed",
    "连接已断开": "Disconnected",
    "连接接口地址失败：": "Failed to connect to endpoint URL: ",
    "连接超时": "Connection timed out",
    "连通正常": "Connected",
    "退换货 / A-to-Z 纠纷": "Returns / A-to-Z Claims",
    "退款": "Refund",
    "退货折损预留率 (%)": "Return Allowance (%)",
    "适用于启动页面选择「沿用默认设置」的环境。": "Applies to profiles with Startup Page set to \"Use Default\".",
    "适用范围": "Scope",
    "选中的环境有": "Selected profiles include ",
    "选品利润与定价测算": "Product Profit & Pricing Calculator",
    "选品名称 / SKU 编号": "Product Name / SKU",
    "选品名称 / 平台": "Product / Platform",
    "选品测算立项档案库": "Product Sourcing & Margin Archive",
    "选品测算记录不存在": "Product evaluation record not found",
    "选填，Fernet 本地加密保存": "Optional, encrypted locally with Fernet",
    "选填，留空不修改已存密码": "Optional; leave blank to keep saved password",
    "选择 Discord · 社群管理号": "Select Discord · Community",
    "选择 Facebook · 公共主页号": "Select Facebook · Page",
    "选择 Instagram · 视觉种草号": "Select Instagram · Visual",
    "选择 LinkedIn · B2B 品牌号": "Select LinkedIn · B2B Brand",
    "选择 Pinterest · 灵感图钉号": "Select Pinterest · Pins",
    "选择 Reddit · 社区口碑号": "Select Reddit · Community",
    "选择 Telegram · 频道运营号": "Select Telegram · Channel",
    "选择 TikTok · 短视频主号": "Select TikTok · Main",
    "选择 X · 推文运营号": "Select X · Posts",
    "选择 YouTube · 频道主号": "Select YouTube · Channel",
    "选择「沿用默认设置」并开启此项后，": "When \"Use default\" is selected and enabled,",
    "选择「沿用默认设置」并开启此项后，有头 Chromium 的首个标签页显示当前环境的工作台，无头 Chromium 打开空白页。": "When \"Use default\" is selected and enabled, headed Chromium opens the profile workbench in the first tab, while headless Chromium opens a blank page.",
    "选择代理文件": "Select proxy file",
    "选择代理池里已有的代理（可选）": "Select a proxy from pool (optional)",
    "选择平台预置模版或新建自定义模版模拟真人浏览与停留，自动积累 Cookie 与账号信誉": "Pick a platform preset or create a custom template to simulate human browsing and build Cookies and account trust",
    "选择或输入，如 X / Walmart / ChatGPT": "Select or enter, e.g., X / Walmart / ChatGPT",
    "选择本页全部环境": "Select all profiles on this page",
    "选择模型": "Select model",
    "选择此环境的 Cookie 文件": "Select Cookie file for this profile",
    "选择目标分组": "Select target group",
    "选择目标窗口": "Select target window",
    "选择窗口（可多选）": "Select windows (multi-select)",
    "选择要同步的内容": "Select content to sync",
    "选择要导入的店铺窗口（需先关闭窗口）": "Select store window to import (must be closed)",
    "选择阻止后，": "When set to Block,",
    "选项": "Options",
    "逐行识别结果": "Line-by-line results",
    "通义千问 (百炼)": "Qwen (Bailian)",
    "通用网页（自定义站点）": "General Web (Custom Site)",
    "通过": "Passed",
    "遇验证已暂停": "Paused for verification",
    "邮政编码": "Postal Code",
    "邮箱": "Email",
    "邮箱窗": "Email Window",
    "配置": "Configure",
    "配置与代理检查": "Config & Proxy Check",
    "配置卖家账密与实时 2FA": "Configure Seller Credentials & Live 2FA",
    "配置文件中的 profiles 必须是列表。": "profiles in the config file must be a list.",
    "配置文件应包含环境列表。": "Config file must contain a profile list.",
    "配置文件的 version 必须是整数。": "The config file version must be an integer.",
    "配置记录": "Config History",
    "配置账号 / 2FA": "Configure Account / 2FA",
    "采用零噪点原生同宿主 GPU 画像避免触发 Sentinel 算力降智，自动对齐出口国家时区与语言": "Uses a zero-noise native same-host GPU fingerprint to avoid Sentinel compute throttling and auto-aligns timezone and language to the exit country",
    "采购 ROI · 保本 ROAS": "Sourcing ROI · Break-Even ROAS",
    "采集:": "Scrape:",
    "采集中": "Scraping",
    "采集任务不存在": "Scrape task not found",
    "采集任务正在运行中": "Scrape task is already running",
    "采集结果列表": "Scraped Results",
    "采集网页快照截图": "Capture page screenshot",
    "重命名": "Rename",
    "重命名分组": "Rename Group",
    "重命名失败": "Failed to rename",
    "重命名对话": "Rename Chat",
    "重复": "Repeat",
    "重新检测": "Re-check",
    "重新检测 IP": "Re-check IP",
    "重新生成": "Regenerate",
    "重新生成自洽指纹画像": "Regenerate coherent fingerprint",
    "重新自检": "Re-run self-check",
    "重置": "Reset",
    "重置指纹": "Reset Fingerprint",
    "重置指纹画像": "Reset Fingerprint Profile",
    "重置预览设置": "Reset preview settings",
    "鉴权失败（HTTP": "Authentication failed (HTTP",
    "针对窗口「": "For window \"",
    "链接": "Link",
    "链接粘贴进「代理 IP」或窗口行内的编辑按钮，系统会自动解析协议、检测出口地区并对齐时区与语言。未绑定代理的窗口默认走本机直连 IP。": "Paste a proxy URL into \"Proxy IP\" or the row's edit button to auto-detect protocol, exit region, timezone, and locale. Windows without a proxy use your direct local IP.",
    "销售净利率 (Net Margin)": "Net Margin",
    "锁固定 IP": "Lock Static IP",
    "闲置自动休眠": "Auto-sleep when idle",
    "闲置超期或手动休眠的窗口会在此保留标签页与登录态": "Idle or manually slept windows keep their tabs and login state here",
    "闲置超期自动保存网页与登录态": "Auto-save tabs & login state on idle timeout",
    "间隔必须是数字": "Interval must be a number",
    "间隔范围 1–1440 分钟": "Interval range: 1–1440 min",
    "队列明细": "Queue Details",
    "防 PoW 降智 · 纯净真机": "Anti-PoW Throttle · Clean Device",
    "防关联": "Anti-Link",
    "防关联保护已开启：未绑定代理 IP 时禁止用本机网络直接打开，点击可关闭": "Isolation guard on: blocks direct launch without a proxy IP (click to disable)",
    "防关联保护拦截：严禁使用主力店铺窗口「": "Anti-Link Guard blocked: Never use main store window \"",
    "防关联保护拦截：店铺已锁定固定 IP (": "Anti-Link Guard blocked: Store is locked to a fixed IP (",
    "防关联保护拦截：店铺窗口（": "Anti-Link Guard blocked: Store window (",
    "防关联保护拦截：当前代理 IP (": "Anti-Link Guard blocked: Current proxy IP (",
    "防关联保护拦截：当前代理 IP 与店铺「": "Anti-Link Guard blocked: Current proxy IP and store \"",
    "防关联保护拦截：该店铺尚未绑定代理 IP，已禁止用本机网络直接打开": "Anti-Link Guard blocked: This store has no bound proxy IP; direct connection via local network is disabled",
    "防关联拦截 / IP 风险": "Anti-Linkage Block / IP Risk",
    "防封指纹策略": "Anti-ban Fingerprint Policy",
    "防封稳定环境（WebRTC 锁代理 · 同宿主真机画像）": "Anti-Ban Stable Profile (WebRTC Proxy Lock · Same-Host Device Fingerprint)",
    "防封稳定窗": "Anti-Ban Window",
    "防异地二审 · 长效会话": "Anti-Geo-Review · Long Session",
    "防泄露对齐": "Leak Alignment",
    "防跟卖与购物车监控概览": "Hijacker & BuyBox Monitor Overview",
    "阶梯养号": "Phased Warm-up",
    "阶梯养号]": "Tiered Warm-up]",
    "阻断": "Block",
    "限制后，网页无法读取 2D 画布像素，部分图片编辑和画布导出功能可能无法使用。": "When restricted, pages cannot read 2D canvas pixels; some image editing and canvas export features may break.",
    "限制后，网页最多读到 4 个逻辑处理器和 4 GiB 近似设备内存。低于上限时沿用原读数。": "When restricted, pages see at most 4 logical cores and 4 GiB of approximate memory. Lower actual values are kept.",
    "限制用于渲染网页的进程数。站点隔离可能需要额外进程。": "Limit processes used for page rendering. Site Isolation may require extra processes.",
    "限制网页通过 WebGL 调试扩展读取显卡厂商和型号。3D 绘图仍可使用。": "Restrict pages from reading GPU vendor and renderer via WebGL debug extensions. 3D rendering still works.",
    "限制长期存活的 JavaScript 对象占用的堆空间。": "Limit heap space used by long-lived JavaScript objects.",
    "随机延后 0–N 分钟触发，防止整点机械规律风控": "Randomize start by 0–N min to avoid exact-hour bot patterns",
    "随机时间偏移（±分钟，防准点机器人特征）": "Random time jitter (±min, avoids exact-hour triggers)",
    "随窗口持久化": "Persist per window",
    "隐于无形，千窗同往": "Unseen, moving as one",
    "隐藏": "Hide",
    "隐藏实时画面": "Hide live view",
    "零利保本售价 (Break-Even)": "Break-Even Price",
    "需检查": "Needs Review",
    "需要主机、端口；账号和密码请成对提供": "Host and port required; provide username and password together",
    "需要填入的搜索词或表单文本": "Search query or form text to enter",
    "需选择版本": "Version required",
    "需验登录态": "Auth Check Needed",
    "静音": "Mute",
    "静默 Cookie 站点轨迹预热": "Silent Cookie & Site Warm-up",
    "非店铺买家侦察号盯防 BuyBox 购物车抢夺、生成 Cease & Desist 警告信并联动采集差评痛点": "Non-store scout accounts monitor BuyBox hijacks, draft Cease & Desist letters, and collect negative review insights",
    "音视频采集已阻止": "Media capture blocked",
    "音频噪声": "Audio Noise",
    "音频噪声种子无效": "Invalid audio noise seed",
    "页面加载": "Page Load",
    "页面加载失败：": "Page load failed: ",
    "页面就绪": "Page Ready",
    "页面已读取": "Page loaded",
    "页面快照": "Page Snapshot",
    "页面未返回正文快照和 URL": "Page did not return a text snapshot or URL",
    "页面标题": "Page Title",
    "页面滚轮": "Page Scroll",
    "页面点击与拟人输入": "Clicks & Human-like Typing",
    "页面自然停留与滚动": "Natural page dwell and scrolling",
    "页）": " pages)",
    "项目": "Item",
    "顺带点进页面内子链接深挖详情": "Also follow sub-links for deeper details",
    "预估单件净利润": "Est. Net Profit / Unit",
    "预置模版": "Presets",
    "预览配置不能与旧版 fingerprint 对象同时传入": "Preview config cannot be passed together with the legacy fingerprint object",
    "预览页面未在限定时间内加载完成": "Preview page failed to load within the time limit",
    "预设": "Preset",
    "预设值": "Preset",
    "预设值与浏览器实测值对照": "Preset vs. Measured Values",
    "预设站点池": "Preset Site Pool",
    "风控等级": "Risk Level",
    "首尔": "Seoul",
    "首条发布时间": "First Post Time",
    "香港": "Hong Kong",
    "驻留 0 · 休眠 0": "Resident 0 · Sleeping 0",
    "驻留窗口": "Resident Windows",
    "驻留运行窗口": "Resident Active Windows",
    "骗": "Scam",
    "高意向 B2B 询盘": "High-Intent B2B Leads",
    "高意向询盘与舆情": "High-Intent Leads & Sentiment",
    "高毛利推荐立项": "High-Margin Picks",
    "高稳态防封": "High-Stability Anti-Ban",
    "默认 0；续读时传上次返回的 next_text_offset。": "Default 0; pass the previous next_text_offset to continue reading.",
    "默认 25": "Default 25",
    "默认传 none 保持外部窗口静默不动；仅当用户明确要求排列桌面窗口时才传布局": "Defaults to none to keep external windows untouched; only pass a layout when the user explicitly asks to arrange desktop windows",
    "默认传 none（保持后台静默不跳前）；仅当用户明确要求在桌面上排列外部窗口时才传 grid / horizontal / cascade": "Defaults to none (stay silent in background without focusing); only pass grid / horizontal / cascade when the user explicitly asks to arrange external windows on desktop",
    "默认侦察池": "Default Scout Pool",
    "默认兴趣搜索词（选填）": "Default interest keywords (optional)",
    "默认安全执行模式": "Default Safe Execution Mode",
    "默认展示": "Default View",
    "默认模型": "Default Model",
    "鼠标点击": "Mouse Click",
    "（Chromium 不支持）": "(Not supported in Chromium)",
    "（仅支持 HTTP、HTTPS、SOCKS5）": "(HTTP, HTTPS, SOCKS5 only)",
    "（使用内核默认 UA）": "(Use kernel default UA)",
    "（剩余": "(Remaining: ",
    "（即将自动重启面板）…": "(Panel will restart automatically)…",
    "（可在 OpenAI 或兼容中转接口中配置支持 whisper-1 的密钥，或使用 Chrome / Safari 打开控制台进行免密钥实时听写）": "(Configure an API key supporting whisper-1 in OpenAI or a compatible relay, or open the console in Chrome / Safari for keyless live dictation)",
    "（已保存）": "(Saved)",
    "（应为 HH:MM）": "(Expected HH:MM)",
    "（待确认发布）": "(Pending publish confirmation)",
    "（暂无）": "(None)",
    "（本机未安装）": "(Not installed locally)",
    "）· 原生宽带信誉良好": ") · Clean native broadband reputation",
    "）· 机房 IP 易触发": ") · Datacenter IP prone to ",
    "）· 高风控平台建议使用家庭/静态住宅宽带 IP": ") · Residential or static ISP IP recommended for high-risk platforms",
    "）可直接访问": ") is directly accessible",
    "）已开启防关联保护，禁止加入爬虫轮转号池": ") has Anti-Link Guard enabled and cannot be added to the scraper rotation pool",
    "），可在设置中调整": "), adjustable in Settings",
    "），已触发防跳锁拦截": "), IP-jump lock triggered",
    "），建议立即更换或重测": "), recommend replacing or retesting immediately",
    "），建议绑定独立静态代理防止出口 IP 变动": "), bind a dedicated static proxy to prevent exit IP changes",
    "），极易触发操纵评论封店，请使用纯净售后关怀措辞": "), high risk of review-manipulation ban; use neutral after-sales care wording",
    "），疑似触发平台限流，建议暂停硬广发帖并排入 48h 站内刷流养号": "), suspected platform throttling; pause hard-sell posts and schedule 48h organic browsing warm-up",
    "），访问": "), accessing ",
    "），请先关闭其他环境": "), close other profiles first",
    "），请检查 API Key 是否正确": "), verify your API Key",
    "，UA 系统为": ", UA OS is ",
    "，与宿主机系统一致无伪装破绽": ", consistent with the host system with no spoofing flaws",
    "，且无同平台撞 IP": ", with no same-platform IP collision",
    "，可核对请求头和网页读到的 UA。": ", to verify request headers and the page-read UA.",
    "，多账号高频并发易关联风控": ", high-frequency multi-account concurrency risks linkage flags",
    "，当前支持 1 至": ", currently supports 1 to ",
    "，请选择同一主版本或更高版本。测试旧内核时请新建环境。": ", select the same major version or newer. Create a new profile to test older kernels."
};

  const EN_TPLS = [
    [
        "新号冷启动防呆锁拦截：窗口「${X}」当前处于阶梯养号 Day ${X}/${X} 冷启动期，前 3~4 天盲目发帖极易触发 0 播限流或封号。请先推进养号，或在阶梯养号页手动解除防呆锁。",
        "Cold-Start Safeguard Triggered: Window \"${1}\" is in Day ${2}/${3} of its tiered warmup period. Posting during the first 3–4 days carries a high risk of zero-view throttling or suspension. Complete warmup first, or manually override the safeguard on the Tiered Warmup page."
    ],
    [
        "平台合规红线拦截：回复草稿包含疑似诱导改评/删差评敏感词（${X}），极易触发操纵评论封店，请使用纯净售后关怀措辞",
        "Compliance Block: Draft reply contains sensitive terms (${1}) that may appear to incentivize review edits or removals, risking store suspension for review manipulation. Use neutral after-sales support phrasing instead."
    ],
    [
        "近 ${X} 条内容连续 0 播/极低曝光（7天播放 ${X}），疑似触发平台限流，建议暂停硬广发帖并排入 48h 站内刷流养号",
        "Last ${1} posts had consecutive 0 views or ultra-low reach (${2} views in 7d), indicating likely throttling. Pause promotional posts and schedule a 48h in-app browsing warmup."
    ],
    [
        "防关联保护拦截：当前代理 IP (${X}) 与店铺锁定的固定 IP (${X}) 不一致，已阻止打开以防异地跳 IP 触发平台验证",
        "Anti-Association Block: Current proxy IP (${1}) does not match the store's locked static IP (${2}). Launch blocked to prevent IP mismatch from triggering platform verification."
    ],
    [
        "防关联保护拦截：严禁使用主力店铺窗口「${X}」去抓取前台竞品/跟卖页，请选择普通买家侦察号",
        "Anti-Association Block: Do not use primary store window \"${1}\" to scrape competitor or buy-box pages. Use a regular buyer scout account instead."
    ],
    [
        "发现新版本 v${X}${X}。升级仅替换客户端程序，全部浏览器窗口、Cookie 登录态与本地配置 100% 保留。",
        "New version v${1}${2} available. Upgrading only replaces the client binary—all browser profiles, cookies, login sessions, and local settings are 100% preserved."
    ],
    [
        "v${X} 安装包已校验通过并为您打开，拖入 Applications 覆盖即可（本地窗口数据与登录态 100% 保留）。",
        "v${1} installer verified and opened. Drag into Applications to replace (local profile data and sessions are 100% preserved)."
    ],
    [
        "此环境已使用 Chromium ${X}，请选择同一主版本或更高版本。测试旧内核时请新建环境。",
        "This profile already uses Chromium ${1}. Select the same major version or newer, or create a new profile to test older kernels."
    ],
    [
        "防关联保护拦截：店铺窗口（${X}）已开启防关联保护，禁止加入爬虫轮转号池",
        "Anti-Association Block: Store window (${1}) has anti-association protection enabled and cannot be added to the scraper rotation pool"
    ],
    [
        "本次指定了 ${X} 个不同窗口，超过单批上限。请分批读取，每批最多 ${X} 个窗口。",
        "${1} distinct windows specified, exceeding the single-batch limit. Please read in batches of up to ${2} windows."
    ],
    [
        "签名校验通过，正在安全保存窗口状态并升级至 v${X}（即将自动重启面板）…",
        "Signature verified. Safely saving window states and upgrading to v${1} (panel will restart automatically)…"
    ],
    [
        "防关联保护拦截：当前代理 IP 与店铺「${X}」重复共用，禁止多店使用同一个 IP",
        "Anti-Association Block: Current proxy IP is already used by store \"${1}\". Sharing one IP across multiple stores is prohibited."
    ],
    [
        "AI 防封保护拦截：当前代理出口 IP (${X}) 与锁定固定 IP (${X}) 不一致，已阻止跳 IP 启动",
        "AI anti-ban protection: current proxy exit IP (${1}) differs from pinned IP (${2}); launch blocked to prevent IP jump"
    ],
    [
        "防关联保护拦截：店铺已锁定固定 IP (${X})，当前代理尚未测速确认出口 IP",
        "Anti-Association Block: Store is locked to static IP (${1}), and the current proxy's exit IP has not been verified yet"
    ],
    [
        "此配置文件的格式版本为 ${X}，当前支持 1 至 ${X}。此次未导入任何环境。",
        "This config file uses format version ${1}, while versions 1 to ${2} are supported. No profiles were imported."
    ],
    [
        "当前使用系统网络（${X}），建议绑定独立静态代理防止出口 IP 变动",
        "Currently using system network (${1}). Binding a dedicated static proxy is recommended to prevent exit IP changes"
    ],
    [
        "尚未配置 ${X} API Key，请点击右上角接口设置图标或前往「设置」填写。",
        "${1} API key not configured. Click the API settings icon in the top right or go to Settings."
    ],
    [
        "已派发差评痛点采集任务「${X}」，可前往数据采集工作台执行",
        "Dispatched review pain-point scraping task \"${1}\". Run it in Data Scraper."
    ],
    [
        "成本拆解：头程到岸 $${X} + 尾程 $${X} + 平台佣金 $${X} + 营销佣金 $${X} + 退货损耗 $${X}",
        "Cost Breakdown: First-leg landed $${1} + Last-mile $${2} + Platform fee $${3} + Marketing fee $${4} + Return loss $${5}"
    ],
    [
        "当前使用系统网络（${X} · ${X}），访问 ${X} 建议绑定美/日/新/英独立代理",
        "Currently using system network (${1} · ${2}). Binding a dedicated US/JP/SG/UK proxy is recommended for accessing ${3}"
    ],
    [
        "代理国家 (${X}) 与登记站点 (${X}) 不一致，请确认是否为跨区运营",
        "Proxy country (${1}) differs from registered site (${2}); confirm if operating cross-region"
    ],
    [
        "本机可用 ${X} 个版本。选择具体版本可固定此窗口的内核。",
        "${1} local versions available. Select one to pin this window's kernel."
    ],
    [
        "${X}（${X}）· 机房 IP 易触发 ${X} 算力降智或循环验证，建议换住宅/ISP 宽带",
        "${1} (${2}) · Datacenter IPs may trigger ${3} throttling or CAPTCHA loops; switch to residential/ISP broadband"
    ],
    [
        "出口 IP 已偏离锁定值（原锁定 ${X} ≠ 当前 ${X}），已触发防跳锁拦截",
        "Exit IP deviated from pinned IP (pinned ${1} ≠ current ${2}); anti-jump lock triggered"
    ],
    [
        "代理延迟偏高（${X} ms），可能影响视频上传与推荐流加载",
        "High proxy latency (${1} ms); may slow video uploads and feed loading"
    ],
    [
        "检测到站点验证页 (${X})，已暂停该窗口避免触发风控",
        "Site verification page detected (${1}); window paused to avoid triggering risk controls"
    ],
    [
        "该接口需要填写有效的 ${X} API Key 后才能拉取模型列表",
        "A valid ${1} API key is required to fetch the model list from this endpoint"
    ],
    [
        "出口 ${X} 位于受限地区 (${X})，访问 ${X} 极易触发拦截或封号",
        "Exit ${1} is in a restricted region (${2}); accessing ${3} carries a high risk of blocks or bans"
    ],
    [
        "永久删除「${X}」及其本地浏览数据？此操作无法撤销。",
        "Permanently delete \"${1}\" and its local browsing data? This action cannot be undone."
    ],
    [
        "请选择支持「${X}」限制的内核，或将该设置改为标准。",
        "Select a browser core that supports \"${1}\" restrictions, or switch this setting to Standard."
    ],
    [
        "中期活跃：搜索兴趣词并执行 ${X} 轮惯性滚动浏览",
        "Mid-stage activity: search interest keywords and run ${1} rounds of natural scrolling"
    ],
    [
        "选中的环境有 ${X} 个已不存在，请刷新后重新选择",
        "${1} selected profile(s) no longer exist. Please refresh and select again"
    ],
    [
        "需要安装支持${X}权限的 Moltskin Chromium，才能以阻止模式启动。",
        "Requires Moltskin Chromium with ${1} permission support to launch in block mode."
    ],
    [
        "Day ${X} 稳态期：完成预热周期，账号可正常排期发布",
        "Day ${1} Steady State: Warmup complete; account ready for scheduled publishing"
    ],
    [
        "已拟人逐字输入 ${X} 个字符（零剪贴板粘贴事件）",
        "Typed ${1} characters with human-like pacing (zero paste events)"
    ],
    [
        "已将 ${X} 条线索转去社媒跟进，并生成联系草稿",
        "Sent ${1} leads to social outreach with contact drafts generated"
    ],
    [
        "还有 ${X} 个环境在运行，请先关闭再导出登录态",
        "${1} profile(s) are still running. Please close them before exporting session state"
    ],
    [
        "${X}（${X}）· 高风控平台建议使用家庭/静态住宅宽带 IP",
        "${1} (${2}) · Home or static residential IP recommended for high-risk platforms"
    ],
    [
        "代理通道异常（状态：${X}），建议立即更换或重测",
        "Proxy tunnel abnormal (status: ${1}); replace or retest"
    ],
    [
        "今日打开次数已达上限（${X}），可在设置中调整",
        "Daily launch limit reached (${1}); adjust in Settings"
    ],
    [
        "按窗口读取页面和截图，每批最多 ${X} 个窗口",
        "Read pages and screenshots by window, up to ${1} windows per batch"
    ],
    [
        "全部店铺 IP 检测完成：${X} 正常 · ${X} 提示 · ${X} 未绑/异常",
        "All store IP checks done: ${1} OK · ${2} warnings · ${3} unbound/error"
    ],
    [
        "${X} 防封稳定环境（WebRTC 锁代理 · 同宿主真机画像）",
        "${1} anti-ban profile (WebRTC proxy-locked · host-matched fingerprint)"
    ],
    [
        "完成 ${X} 站内推荐流拟人刷流养号（访问 ${X}/${X} 页）",
        "Completed ${1} feed warmup with human-like browsing (${2}/${3} pages visited)"
    ],
    [
        "窗口「${X}」尚未启动，请先打开窗口后再填入",
        "Window \"${1}\" is not running yet. Open the window before autofilling"
    ],
    [
        "选择支持${X}权限的已安装内核后可设置。",
        "Available after selecting an installed core that supports ${1} permissions."
    ],
    [
        "未从该接口地址获取到可用模型列表${X}",
        "No available models retrieved from this endpoint${1}"
    ],
    [
        "检查新版本失败，请确认网络可访问 GitHub（${X}）",
        "Update check failed. Ensure your network can reach GitHub (${1})"
    ],
    [
        "已读取 ${X}/${X} 个窗口的页面，已获取 ${X}/${X} 张截图",
        "Read pages from ${1}/${2} windows; captured ${3}/${4} screenshots"
    ],
    [
        "实时主从同步：运行中（已同步 ${X} 次操作）",
        "Live Window Sync: Running (${1} actions synced)"
    ],
    [
        "当前 ${X} 无其他店铺共用该代理或出口 IP",
        "No other stores currently share this proxy or exit IP with ${1}"
    ],
    [
        "已成功绑定独享代理并锁定白名单 IP：${X}",
        "Bound dedicated proxy and locked whitelisted IP: ${1}"
    ],
    [
        "（${X} 个运行中窗口将在下次重启后生效）",
        "(${1} running windows will apply on next restart)"
    ],
    [
        "已达到并发上限（${X}），请先关闭其他环境",
        "Concurrency limit reached (${1}); close other profiles first"
    ],
    [
        "环境数量已达上限（${X}），可在设置中调整",
        "Profile limit reached (${1}). You can adjust this in Settings"
    ],
    [
        "已检测 ${X} 家店铺 IP：${X} 正常 · ${X} 提示 · ${X} 未绑/异常",
        "Checked ${1} store IPs: ${2} OK · ${3} warnings · ${4} unbound/error"
    ],
    [
        "${X} · ${X} 站 · 确认 IP 正常前不会访问卖家后台",
        "${1} · ${2} Site · Seller portal won't open until IP is verified"
    ],
    [
        "多窗口并发任务完成（成功 ${X}/${X} 个窗口）",
        "Multi-window task completed (${1}/${2} windows succeeded)"
    ],
    [
        "已打开 ${X} 创作者页面并${X}（待确认发布）",
        "Opened ${1} creator page and ${2} (awaiting publish confirmation)"
    ],
    [
        "${X}并拟人滚动停留，前 ${X} 天禁发帖保护",
        "${1} with human-like scrolling and dwell; posting disabled for the first ${2} days"
    ],
    [
        "多窗口并发巡检页面状态（${X} 个窗口）",
        "Inspecting page status across ${1} windows"
    ],
    [
        "已复制全部 ${X} 个去重邮箱到剪贴板",
        "Copied all ${1} unique emails to clipboard"
    ],
    [
        "已读取记忆（人设 ${X} · ${X} · ${X} 条规则 · ${X} 条轨迹）",
        "Loaded memory (persona ${1} · ${2} · ${3} rules · ${4} traces)"
    ],
    [
        "已检测 ${X} 个窗口：${X} 通过 · ${X} 有建议 · ${X} 拦截",
        "Checked ${1} windows: ${2} passed · ${3} advisory · ${4} blocked"
    ],
    [
        "已锁定固定出口 IP ${X}，且无同平台撞 IP",
        "Pinned static exit IP ${1}; no same-platform IP collision"
    ],
    [
        "已完成一次养号浏览（当前第 ${X}/${X} 天）",
        "Warm-up browsing complete (Day ${1}/${2})"
    ],
    [
        "${X} · ${X}，与宿主机系统一致无伪装破绽",
        "${1} · ${2}, matches host OS with no spoofing leaks"
    ],
    [
        "${X} 家未绑代理（禁止本机直连打开）",
        "${1} without proxy (direct connection blocked)"
    ],
    [
        "已将 ${X} 个平台主页添加到启动页",
        "Added ${1} platform homepages to startup tabs"
    ],
    [
        "已完成 ${X} 互动通知页时间片巡检",
        "Completed ${1} notification tab time-slice check"
    ],
    [
        "批量启动并排列 ${X} 个浏览器窗口",
        "Batch launch and arrange ${1} browser windows"
    ],
    [
        "日常浏览：${X} 页面自然停留与滚动",
        "Daily browsing: natural dwell and scroll on ${1}"
    ],
    [
        "${X}并拟人滚动停留，日常活跃保号",
        "${1} with human-like scrolling and dwell for daily account maintenance"
    ],
    [
        "无法连接本地浏览器调试端口：${X}",
        "Unable to connect to local browser debug port: ${1}"
    ],
    [
        "不支持的社媒素材格式 '${X}'（支持 mp4/mov/webm/jpg/png/webp/gif）",
        "Unsupported media format '${1}' (supported: mp4/mov/webm/jpg/png/webp/gif)"
    ],
    [
        "站点区域 (${X}) 与代理国家 (${X}) 不一致",
        "Site region (${1}) does not match proxy country (${2})"
    ],
    [
        "出口与锁定的固定 IP ${X} 完全一致",
        "Exit matches pinned static IP ${1}"
    ],
    [
        "已完成养号预热（访问 ${X}/${X} 个站点）",
        "Warmup complete (${1}/${2} sites visited)"
    ],
    [
        "多窗口并发编排执行（${X} 个窗口）",
        "Orchestrated multi-window execution (${1} windows)"
    ],
    [
        "已读取页面快照（${X} 个交互元素）",
        "Read page snapshot (${1} interactive elements)"
    ],
    [
        "窗口「${X}」尚未运行，请先打开窗口",
        "Window \"${1}\" is not running. Please open the window first"
    ],
    [
        "还有 ${X} 个环境在运行，请先关闭",
        "${1} profile(s) are still running. Please close them first"
    ],
    [
        "已将「${X}」保存至选品测算立项表",
        "Saved \"${1}\" to product shortlist"
    ],
    [
        "${X}，多账号高频并发易关联风控",
        "${1}; high-frequency concurrency across accounts risks linkage detection"
    ],
    [
        "不支持的代理协议：${X}（仅支持 HTTP、HTTPS、SOCKS5）",
        "Unsupported proxy protocol: ${1} (only HTTP, HTTPS, and SOCKS5 are supported)"
    ],
    [
        "${X} 鉴权失败（HTTP ${X}），请检查 API Key 是否正确",
        "${1} authentication failed (HTTP ${2}); check your API key"
    ],
    [
        "代理出口 IP 已漂移（当前 ${X} ≠ 锁定 ${X}）",
        "Proxy exit IP drifted (current ${1} ≠ pinned ${2})"
    ],
    [
        "已成功免重登写入 ${X} 条卖家 Cookie",
        "Wrote ${1} seller cookies for passwordless login"
    ],
    [
        "已按出口 ${X}（${X}）对齐：${X} · ${X}。保存后生效。",
        "Aligned to exit ${1} (${2}): ${3} · ${4}. Save to apply."
    ],
    [
        "在 `${X}` 拟人逐字输入内容（约 ${X} 字）",
        "Human-like typing in `${1}` (~${2} chars)"
    ],
    [
        "实时验证码预览：${X}（剩余有效 ${X}s）",
        "Live Code Preview: ${1} (${2}s remaining)"
    ],
    [
        "✓ 已从接口拉取 ${X} 个可用模型",
        "✓ Fetched ${1} available models from API"
    ],
    [
        "已读取 ${X}，请核对预览后导入。",
        "Loaded ${1}. Review the preview before importing."
    ],
    [
        "已并发就绪 ${X}/${X} 个浏览器窗口",
        "${1}/${2} browser windows ready"
    ],
    [
        "代理已绑定，但检测未通过：${X}",
        "Proxy bound, but check failed: ${1}"
    ],
    [
        "已向 ${X} 个窗口分发独立文案",
        "Distributed unique text to ${1} windows"
    ],
    [
        "已在 ${X} 个窗口同步打开网址",
        "Opened URL across ${1} windows"
    ],
    [
        "已在 ${X} 个窗口完成仿真输入",
        "Completed human-like typing in ${1} windows"
    ],
    [
        "已宫格排列并置顶 ${X} 个窗口",
        "Tiled in grid and pinned ${1} windows"
    ],
    [
        "浏览器在启动完成前退出（${X}）",
        "Browser exited before startup completed (${1})"
    ],
    [
        "反检测安全策略禁止调用 ${X}",
        "Anti-detect security policy blocks calling ${1}"
    ],
    [
        "该窗口当前不可自动休眠：${X}",
        "This window cannot auto-sleep right now: ${1}"
    ],
    [
        "书签地址必须以 http:// 或 https:// 开头：${X}",
        "Bookmark URL must start with http:// or https://: ${1}"
    ],
    [
        "WebRTC 已强制走代理 · 语言 ${X} · 时区 ${X}",
        "WebRTC routed via proxy · Language ${1} · Timezone ${2}"
    ],
    [
        "出口 IP 已变动（原锁定 ${X} ≠ 当前 ${X}）",
        "Exit IP changed (pinned ${1} ≠ current ${2})"
    ],
    [
        "[Day ${X}/${X} 阶梯养号] ${X} 垂直刷流互动",
        "[Day ${1}/${2} Phased Warmup] ${3} niche feed engagement"
    ],
    [
        "巡检完成：${X} · 粉丝 ${X} · 近7天曝光 ${X}",
        "Inspection complete: ${1} · Followers ${2} · 7d impressions ${3}"
    ],
    [
        "${X}登录密码（Fernet 本地加密保存）",
        "${1}Password (encrypted locally with Fernet)"
    ],
    [
        "等待页面条件超时（${X}s）：当前 URL=${X}",
        "Timed out waiting for page condition (${1}s): current URL=${2}"
    ],
    [
        "不支持的 CRX 扩展格式版本（v${X}）",
        "Unsupported CRX extension format version (v${1})"
    ],
    [
        "检测正常 · 进入 ${X} 卖家后台 ↗",
        "Check passed · Open ${1} Seller Center ↗"
    ],
    [
        "画像系统 ${X}（使用内核默认 UA）",
        "Fingerprint OS ${1} (using kernel default UA)"
    ],
    [
        "与同平台窗口「${X}」共用代理 IP",
        "Shares proxy IP with \"${1}\" on the same platform"
    ],
    [
        "${X}针对窗口「${X}」执行定时任务：${X}",
        "${1} running scheduled task for window \"${2}\": ${3}"
    ],
    [
        "已按${X}排列并置顶 ${X} 个窗口",
        "Arranged by ${1} and pinned ${2} windows"
    ],
    [
        "已自动填入卖家登录框（${X}）",
        "Autofilled seller login (${1})"
    ],
    [
        "已折叠 ${X} 个历史交互元素",
        "Collapsed ${1} previous interactive elements"
    ],
    [
        "批量启动 ${X} 个浏览器窗口",
        "Batch launch ${1} browser windows"
    ],
    [
        "已创建防关联店铺窗口：${X}",
        "Created anti-detect store profile: ${1}"
    ],
    [
        "已就绪防关联跨境店铺：${X}",
        "Anti-detect store profile ready: ${1}"
    ],
    [
        "不支持的执行确认模式：${X}",
        "Unsupported confirmation mode: ${1}"
    ],
    [
        "不支持的社媒平台标识：${X}",
        "Unsupported social platform ID: ${1}"
    ],
    [
        "备份中的数据库不可用：${X}",
        "Database in backup is unavailable: ${1}"
    ],
    [
        "日常预热：${X}模拟自然停留",
        "Daily warmup: simulate natural dwell on ${1}"
    ],
    [
        "本地调试端口拒绝连接：${X}",
        "Local debug port refused connection: ${1}"
    ],
    [
        "Day 1–${X} 冷启动：${X}积累 Cookie，暂不发帖",
        "Day 1–${1} Cold Start: ${2} building cookies; no posting yet"
    ],
    [
        "多时段格式错误：${X}（应为 HH:MM）",
        "Invalid schedule time format: ${1} (expected HH:MM)"
    ],
    [
        "已导入 ${X} 个环境，跳过 ${X} 条。",
        "Imported ${1} profiles, skipped ${2}."
    ],
    [
        "已更新分组「${X}」（共 ${X} 个窗口）",
        "Updated group \"${1}\" (${2} windows)"
    ],
    [
        "在 `${X}` 拟人逐字输入文案",
        "Human-like typing copy in `${1}`"
    ],
    [
        "已就绪 ${X} 创作者发布页（${X}）",
        "${1} creator publish page ready (${2})"
    ],
    [
        "批量移动分组（${X} 个窗口）",
        "Batch Move to Group (${1} windows)"
    ],
    [
        "多窗口并发执行结果（${X}/${X}）",
        "Multi-window execution results (${1}/${2})"
    ],
    [
        "当前出口（${X}）可直接访问 ${X}",
        "Current exit (${1}) has direct access to ${2}"
    ],
    [
        "${X}${X}（点击管理该平台账密）",
        "${1}${2} (click to manage platform credentials)"
    ],
    [
        "分组「${X}」还没有移入窗口",
        "Group \"${1}\" has no windows yet"
    ],
    [
        "互动积累：${X} 推荐流阅读",
        "Engagement warmup: ${1} For You feed browsing"
    ],
    [
        "已完成 ${X} 个网址动作流",
        "Completed ${1} URL action flows"
    ],
    [
        "已生成防封稳定环境：${X}",
        "Created ban-resistant profile: ${1}"
    ],
    [
        "已生成防封稳定窗口：${X}",
        "Created ban-resistant window: ${1}"
    ],
    [
        "不支持的模型服务商：${X}",
        "Unsupported model provider: ${1}"
    ],
    [
        "拖拽目标元素不可见：${X}",
        "Drag target element is not visible: ${1}"
    ],
    [
        "拖拽起点元素不可见：${X}",
        "Drag source element is not visible: ${1}"
    ],
    [
        "无法启动浏览器进程：${X}",
        "Unable to start browser process: ${1}"
    ],
    [
        "无法建立本地代理桥：${X}",
        "Unable to create local proxy bridge: ${1}"
    ],
    [
        "未找到拖拽目标元素：${X}",
        "Drag target element not found: ${1}"
    ],
    [
        "未找到拖拽起点元素：${X}",
        "Drag source element not found: ${1}"
    ],
    [
        "本地素材文件不存在：${X}",
        "Local asset file does not exist: ${1}"
    ],
    [
        "WebRTC 已锁代理 · 时区 ${X} · 语言 ${X}",
        "WebRTC locked to proxy · Timezone ${1} · Language ${2}"
    ],
    [
        "2FA 验证码：${X}（已复制 · 剩余 ${X}s）",
        "2FA Code: ${1} (Copied · ${2}s left)"
    ],
    [
        "- **所属任务**：${X} · 抓取时间：${X}",
        "- **Task**: ${1} · Captured at: ${2}"
    ],
    [
        "当前 2FA 验证码：${X}（${X}s 后刷新）",
        "Current 2FA Code: ${1} (refreshes in ${2}s)"
    ],
    [
        "出口 IP 漂移：当前 ${X} ≠ 锁定 ${X}",
        "Exit IP drifted: current ${1} ≠ pinned ${2}"
    ],
    [
        "当前 2FA 验证码：${X}（剩余 ${X} 秒）",
        "Current 2FA code: ${1} (${2}s remaining)"
    ],
    [
        "已勾选 ${X} / ${X} 个窗口归入「${X}」",
        "Selected ${1} / ${2} windows for \"${3}\""
    ],
    [
        "不支持的 TOTP 哈希算法：${X}",
        "Unsupported TOTP hash algorithm: ${1}"
    ],
    [
        "拟人填入托管账密/2FA · ${X}",
        "Human-like autofill credentials/2FA · ${1}"
    ],
    [
        "白名单静态 IP 已对齐 (${X})",
        "Whitelisted static IP aligned (${1})"
    ],
    [
        "${X}登录账号 / 邮箱 / 手机",
        "${1}Username / Email / Phone"
    ],
    [
        "代理尚未检测出口 IP (${X})",
        "Proxy exit IP not yet checked (${1})"
    ],
    [
        "不支持的 AI 网页平台：${X}",
        "Unsupported AI web platform: ${1}"
    ],
    [
        "${X}（${X}）· 原生宽带信誉良好",
        "${1} (${2}) · Clean native broadband reputation"
    ],
    [
        "点击发布/提交按钮 (${X})",
        "Click Publish/Submit button (${1})"
    ],
    [
        "已存 ${X}（留空保持不变）",
        "Saved ${1} (leave blank to keep)"
    ],
    [
        "最近一次启动采样 · ${X}",
        "Last launch sample · ${1}"
    ],
    [
        "正在等待 ${X} 确认启动…",
        "Waiting for ${1} to confirm launch…"
    ],
    [
        "系统网络（当前出口：${X}${X}${X}）",
        "System network (current exit: ${1}${2}${3})"
    ],
    [
        "仿真真人逐字输入 · ${X}",
        "Human-like typing · ${1}"
    ],
    [
        "修改窗口代理设置 · ${X}",
        "Update window proxy settings · ${1}"
    ],
    [
        "写入窗口独立记忆 · ${X}",
        "Write profile memory · ${1}"
    ],
    [
        "惯性滚轮浏览页面 · ${X}",
        "Smooth-scrolling page · ${1}"
    ],
    [
        "捕获窗口实时画面 · ${X}",
        "Capture live window view · ${1}"
    ],
    [
        "无痕读取页面结构 · ${X}",
        "Read page structure stealthily · ${1}"
    ],
    [
        "独享代理隔离正常 (${X})",
        "Dedicated proxy isolation healthy (${1})"
    ],
    [
        "读取窗口独立记忆 · ${X}",
        "Read isolated window memory · ${1}"
    ],
    [
        "系统网络（当前出口：${X}）",
        "System Net (Current exit: ${1})"
    ],
    [
        "已创建并选中分组「${X}」",
        "Created and selected group \"${1}\""
    ],
    [
        "已恢复：${X} 个环境配置",
        "Restored: ${1} profile configs"
    ],
    [
        "已添加 ${X} 个养号任务",
        "Added ${1} warm-up tasks"
    ],
    [
        "已选 ${X} 个浏览器环境",
        "${1} browser profiles selected"
    ],
    [
        "当前已是最新版本 v${X}",
        "Already up to date (v${1})"
    ],
    [
        "独立代理出口正常（${X}${X}）",
        "Dedicated proxy exit healthy (${1}${2})"
    ],
    [
        "自动填入登录信息（${X}）",
        "Autofill login credentials (${1})"
    ],
    [
        "已创建自定义模版：${X}",
        "Created custom template: ${1}"
    ],
    [
        "已更新自定义模版：${X}",
        "Updated custom template: ${1}"
    ],
    [
        "不支持的代理协议：${X}",
        "Unsupported proxy protocol: ${1}"
    ],
    [
        "不支持的任务动作：${X}",
        "Unsupported task action: ${1}"
    ],
    [
        "不支持的按键名称：${X}",
        "Unsupported key name: ${1}"
    ],
    [
        "不支持的控制动作：${X}",
        "Unsupported control action: ${1}"
    ],
    [
        "不支持的群控动作：${X}",
        "Unsupported group-control action: ${1}"
    ],
    [
        "本地素材文件为空：${X}",
        "Local asset file is empty: ${1}"
    ],
    [
        "格式不正确的字段：${X}",
        "Malformed field: ${1}"
    ],
    [
        "连接上游代理失败：${X}",
        "Failed to connect to upstream proxy: ${1}"
    ],
    [
        "连接接口地址失败：${X}",
        "Failed to connect to endpoint URL: ${1}"
    ],
    [
        "已开启防关联保护${X}",
        "Anti-detect protection enabled${1}"
    ],
    [
        "第 ${X} 行的 Netscape Cookie 标志无效",
        "Invalid Netscape Cookie flag on line ${1}"
    ],
    [
        "第 ${X} 行的 Netscape Cookie 格式无效",
        "Invalid Netscape Cookie format on line ${1}"
    ],
    [
        "Cookie Robot 养号完成：成功 ${X} 个",
        "Cookie Robot warm-up complete: ${1} succeeded"
    ],
    [
        "Cookie Robot 自动养号（${X} 个环境）",
        "Cookie Robot Auto Warm-up (${1} profiles)"
    ],
    [
        "正在下载 v${X} 安装包（${X} / ${X} MB）…",
        "Downloading v${1} installer (${2} / ${3} MB)…"
    ],
    [
        "⛔ ${X} 家店铺撞 IP 或 IP 变动",
        "⛔ ${1} stores have IP conflicts or IP changes"
    ],
    [
        "已复制 6 位 2FA 验证码：${X}",
        "Copied 6-digit 2FA code: ${1}"
    ],
    [
        "${X} · 打开前代理 IP 检测",
        "${1} · Pre-Launch Proxy IP Check"
    ],
    [
        "代理/出口 IP 与「${X}」冲突",
        "Proxy/exit IP conflicts with \"${1}\""
    ],
    [
        "请先关闭环境再${X} Cookie",
        "Please close the profile before you ${1} Cookies"
    ],
    [
        "画像系统 ${X}，UA 系统为 ${X}",
        "Fingerprint OS ${1}, UA OS ${2}"
    ],
    [
        "共 ${X} 条，覆盖 ${X} 个域名",
        "${1} items total across ${2} domains"
    ],
    [
        "，失败 ${X} 个。首条错误：${X}",
        ", ${1} failed. First error: ${2}"
    ],
    [
        "已按 ${X} 排列 ${X} 个窗口",
        "Arranged ${2} windows by ${1}"
    ],
    [
        "检测完成，可用 ${X} 个",
        "Check complete, ${1} available"
    ],
    [
        "启动浏览器窗口 · ${X}",
        "Launch browser window · ${1}"
    ],
    [
        "多窗口批量启动（${X}/${X}）",
        "Batch-launching windows (${1}/${2})"
    ],
    [
        "${X}/${X} 平台密码待输入",
        "${1}/${2} platform passwords pending"
    ],
    [
        "「${X}」已提交启动请求",
        "Launch requested for \"${1}\""
    ],
    [
        "导入 ${X} 条有效代理",
        "Import ${1} valid proxies"
    ],
    [
        "已分配至 ${X} 个窗口${X}",
        "Assigned to ${1} windows${2}"
    ],
    [
        "已移入回收站 ${X} 个",
        "Moved ${1} to Trash"
    ],
    [
        "成功导入 ${X} 条书签",
        "Imported ${1} bookmarks"
    ],
    [
        "找到 ${X} 个匹配窗口",
        "Found ${1} matching windows"
    ],
    [
        "挂入 ${X} 个本地素材",
        "Attach ${1} local assets"
    ],
    [
        "访问 ${X} 个指定站点",
        "Visit ${1} specified sites"
    ],
    [
        "${X} 接口配置已保存",
        "${1} API config saved"
    ],
    [
        "已完成拟人填入：${X}",
        "Human-like autofill complete: ${1}"
    ],
    [
        "备份包无法解压：${X}",
        "Failed to extract backup archive: ${1}"
    ],
    [
        "未找到匹配元素：${X}",
        "No matching element found: ${1}"
    ],
    [
        "未找到滚动容器：${X}",
        "Scroll container not found: ${1}"
    ],
    [
        "未知的工具调用：${X}",
        "Unknown tool call: ${1}"
    ],
    [
        "滚动容器不可见：${X}",
        "Scroll container is not visible: ${1}"
    ],
    [
        "目标元素不可见：${X}",
        "Target element is not visible: ${1}"
    ],
    [
        "窗口环境不存在：${X}",
        "Window profile does not exist: ${1}"
    ],
    [
        "生成 6 位 2FA 动态码 · ${X}",
        "Generate 6-digit 2FA code · ${1}"
    ],
    [
        "✓ ${X} 接口连通正常（${X} · ${X}ms）",
        "✓ ${1} API connected (${2} · ${3}ms)"
    ],
    [
        "完成 ${X}/${X} · 成功 ${X} · 失败 ${X}",
        "Completed ${1}/${2} · ${3} succeeded · ${4} failed"
    ],
    [
        "上游代理拒绝 CONNECT（${X}）",
        "Upstream proxy refused CONNECT (${1})"
    ],
    [
        "连接 SOCKS5 代理失败：${X}",
        "Failed to connect to SOCKS5 proxy: ${1}"
    ],
    [
        "SOCKS5 隧道建立失败：${X}",
        "SOCKS5 tunnel failed: ${1}"
    ],
    [
        "${X} · 代理 IP 检测报告",
        "${1} · Proxy IP Check Report"
    ],
    [
        "${X} 个网址 · 滑动 ${X} 轮",
        "${1} URLs · ${2} scroll rounds"
    ],
    [
        "修改代理（序号：${X} · ${X}）",
        "Edit Proxy (#${1} · ${2})"
    ],
    [
        "独立代理出口 ${X}（${X} · ${X}）",
        "Dedicated proxy exit ${1} (${2} · ${3})"
    ],
    [
        "准备中…（${X} 个环境）",
        "Preparing… (${1} profiles)"
    ],
    [
        "自定义 (${X} 个标签)",
        "Custom (${1} tags)"
    ],
    [
        "（保留 ${X} 个标签页）",
        "(keep ${1} tabs)"
    ],
    [
        "- 账号人设/语气：${X}",
        "- Account persona/tone: ${1}"
    ],
    [
        "[${X}] 窗口执行异常：${X}",
        "[${1}] Window execution error: ${2}"
    ],
    [
        "${X} · 环境检测报告",
        "${1} · Profile Check Report"
    ],
    [
        "仿真人工输入 · ${X}",
        "Human-like Typing · ${1}"
    ],
    [
        "- 上次停留页面：${X}",
        "- Last visited page: ${1}"
    ],
    [
        "- 独立记忆规则：${X}",
        "- Profile memory rules: ${1}"
    ],
    [
        "差评痛点拆解 · ${X}",
        "Negative review pain-point analysis · ${1}"
    ],
    [
        "已滑动页面至 Y=${X}",
        "Scrolled page to Y=${1}"
    ],
    [
        "按下键盘按键 · ${X}",
        "Press keyboard key · ${1}"
    ],
    [
        "时间片执行中 (${X})",
        "Executing time slice (${1})"
    ],
    [
        "等待页面元素 · ${X}",
        "Wait for page element · ${1}"
    ],
    [
        "网络请求 ${X} 失败：${X}",
        "Network request ${1} failed: ${2}"
    ],
    [
        "连接 ${X} 接口失败：${X}",
        "Failed to connect to ${1} endpoint: ${2}"
    ],
    [
        "上次启动版本 · ${X}",
        "Last launched · ${1}"
    ],
    [
        "管理分组成员 · ${X}",
        "Manage Group Members · ${1}"
    ],
    [
        "已导入 ${X} 个环境",
        "Imported ${1} profiles"
    ],
    [
        "已导入 ${X} 条代理",
        "Imported ${1} proxies"
    ],
    [
        "已导出 ${X} 个环境",
        "Exported ${1} profiles"
    ],
    [
        "批量${X}完成：成功 ${X}${X}",
        "Batch ${1} complete: ${2} succeeded${3}"
    ],
    [
        "拟人输入文案「${X}${X}」",
        "Human-like input text \"${1}${2}\""
    ],
    [
        "社媒素材排期 #${X}",
        "Social media asset schedule #${1}"
    ],
    [
        "请先关闭${X}环境「${X}」",
        "Please close ${1} profile \"${2}\" first"
    ],
    [
        "语音听写中断：${X}",
        "Voice dictation interrupted: ${1}"
    ],
    [
        "代理出口时区 ${X}",
        "Proxy exit timezone ${1}"
    ],
    [
        "代理连接失败：${X}",
        "Proxy connection failed: ${1}"
    ],
    [
        "无法保存环境：${X}",
        "Unable to save profile: ${1}"
    ],
    [
        "未找到标签页 ${X}",
        "Tab not found: ${1}"
    ],
    [
        "未找到输入框：${X}",
        "Input field not found: ${1}"
    ],
    [
        "自动填表完成：${X}",
        "Autofill completed: ${1}"
    ],
    [
        "读取页面结构 ${X}",
        "Read page structure ${1}"
    ],
    [
        "输入框不可见：${X}",
        "Input field is not visible: ${1}"
    ],
    [
        "页面加载失败：${X}",
        "Page failed to load: ${1}"
    ],
    [
        "${X}2FA 密钥（Base32 或 otpauth:// 链接）",
        "${1} 2FA Secret Key (Base32 or otpauth:// URI)"
    ],
    [
        "已向「${X}」写入 ${X} 条 Cookie",
        "Wrote ${2} cookies to \"${1}\""
    ],
    [
        "${X} · ${X} 站 · 检测时间 ${X}",
        "${1} · ${2} Site · Checked ${3}"
    ],
    [
        "返回内容非 JSON (${X})",
        "Response is not valid JSON (${1})"
    ],
    [
        "${X} · 卖家账密与 2FA",
        "${1} · Seller Credentials & 2FA"
    ],
    [
        "（已锁定固定 IP ${X}）",
        "(pinned static IP ${1})"
    ],
    [
        "匹配 ${X} / ${X} 个分组",
        "Matched ${1} / ${2} groups"
    ],
    [
        "已选 ${X} / ${X} 个窗口",
        "Selected ${1} / ${2} windows"
    ],
    [
        "代理已生效：${X} (${X})",
        "Proxy active: ${1} (${2})"
    ],
    [
        "已绑定代理 ${X} (${X})",
        "Bound proxy ${1} (${2})"
    ],
    [
        "拟人输入 (${X} 字)",
        "Human-like typing (${1} chars)"
    ],
    [
        "窗口 #${X}「${X}」已就绪",
        "Window #${1} \"${2}\" is ready"
    ],
    [
        "已永久删除「${X}」。",
        "Permanently deleted \"${1}\"."
    ],
    [
        "（提取到邮箱：${X}）",
        "(extracted email: ${1})"
    ],
    [
        "启动超时（${X} 秒）",
        "Launch timed out (${1}s)"
    ],
    [
        "与第 ${X} 行重复",
        "Duplicate of row ${1}"
    ],
    [
        "发现新版本 v${X}",
        "New version v${1} available"
    ],
    [
        "已归入分组「${X}」",
        "Moved to group \"${1}\""
    ],
    [
        "已关闭窗口「${X}」",
        "Closed window \"${1}\""
    ],
    [
        "检测代理 ${X} 条",
        "Check ${1} proxies"
    ],
    [
        "浏览 ${X} 推荐流",
        "Browse ${1} recommended feed"
    ],
    [
        "已复制邮箱：${X}",
        "Copied email: ${1}"
    ],
    [
        "已添加扩展：${X}",
        "Added extension: ${1}"
    ],
    [
        "${X} 自定义养号",
        "${1} Custom Warmup"
    ],
    [
        "代理不可用：${X}",
        "Proxy unavailable: ${1}"
    ],
    [
        "已拟人点击 ${X}",
        "Human-clicked ${1}"
    ],
    [
        "已按下按键 ${X}",
        "Pressed key ${1}"
    ],
    [
        "未找到环境：${X}",
        "Profile not found: ${1}"
    ],
    [
        "环境不存在：${X}",
        "Profile does not exist: ${1}"
    ],
    [
        "进程退出码 ${X}",
        "Process exit code ${1}"
    ],
    [
        "无法启动 Moltskin Chromium：${X}",
        "Unable to launch Moltskin Chromium: ${1}"
    ],
    [
        "- 序号 #${X} `${X}` 「${X}」 (${X} ${X} · 状态:${X})",
        "- #${1} `${2}` \"${3}\" (${4} ${5} · Status: ${6})"
    ],
    [
        "执行 Cookie Robot 养号 (${X})",
        "Run Cookie Robot warmup (${1})"
    ],
    [
        "运行 Cookie Robot 养号 · ${X}",
        "Run Cookie Robot warmup · ${1}"
    ],
    [
        "已同步 ${X} 条 Cookie${X}",
        "Synced ${1} cookies${2}"
    ],
    [
        "已复制 ${X} 条 Cookie",
        "Copied ${1} cookies"
    ],
    [
        "请先填写 ${X} API Key",
        "Please enter your ${1} API Key first"
    ],
    [
        "${X} 接口返回 HTTP ${X}：${X}",
        "${1} API returned HTTP ${2}: ${3}"
    ],
    [
        "- **来源链接**：${X}",
        "- **Source URL**: ${1}"
    ],
    [
        "✓ 已切换至 ${X}（${X}${X}）",
        "✓ Switched to ${1} (${2}${3})"
    ],
    [
        "【采集流转 · ${X}】",
        "[Scrape Pipeline · ${1}]"
    ],
    [
        "手动 ${X} / 代理 ${X}",
        "Manual ${1} / Proxy ${2}"
    ],
    [
        "预设 ${X} / 实测 ${X}",
        "Preset ${1} / Measured ${2}"
    ],
    [
        "绑定代理 ${X} (${X})",
        "Bind proxy ${1} (${2})"
    ],
    [
        "${X} 等 ${X} 个账号",
        "${1} and ${2} accounts total"
    ],
    [
        "${X} 系统网络(${X})",
        "${1} System Net (${2})"
    ],
    [
        "「${X}」启动失败：${X}",
        "Failed to launch \"${1}\": ${2}"
    ],
    [
        "「${X}」操作失败。",
        "Action failed for \"${1}\"."
    ],
    [
        "分配扩展 · ${X}",
        "Assign Extensions · ${1}"
    ],
    [
        "导出失败 (${X})",
        "Export failed (${1})"
    ],
    [
        "目标环境　${X}（${X}）",
        "Target profile: ${1} (${2})"
    ],
    [
        "请求失败 (${X})",
        "Request failed (${1})"
    ],
    [
        "单页抓取 · ${X}",
        "Single-page scrape · ${1}"
    ],
    [
        "拟人点击 · ${X}",
        "Human-like click · ${1}"
    ],
    [
        "按下按键 `${X}`",
        "Press key `${1}`"
    ],
    [
        "滚动页面 ${X}px",
        "Scroll page ${1}px"
    ],
    [
        "点击元素 `${X}`${X}",
        "Click element `${1}`${2}"
    ],
    [
        "点击发布 · ${X}",
        "Click Publish · ${1}"
    ],
    [
        "等待条件 `${X}`",
        "Wait for condition `${1}`"
    ],
    [
        "指定代理 · ${X}",
        "Assigned proxy · ${1}"
    ],
    [
        "可升级至 v${X}",
        "Update to v${1} available"
    ],
    [
        "${X} 调用失败：${X}",
        "${1} request failed: ${2}"
    ],
    [
        "拟人输入「${X}${X}」",
        "Human-like input \"${1}${2}\""
    ],
    [
        "${X} 窗口挂载",
        "${1} Window Mount"
    ],
    [
        "${X} 选品测算",
        "${1} Product Margin Calc"
    ],
    [
        "实测出口：${X}",
        "Detected Exit: ${1}"
    ],
    [
        "探测失败：${X}",
        "Probe failed: ${1}"
    ],
    [
        "读取失败。${X}",
        "Read failed. ${1}"
    ],
    [
        "${X} 卖家后台",
        "${1} Seller Center"
    ],
    [
        "${X} 响应超时",
        "${1} timed out"
    ],
    [
        "打开页面 ${X}",
        "Open page ${1}"
    ],
    [
        "执行异常：${X}",
        "Execution error: ${1}"
    ],
    [
        "拟人点击 ${X}",
        "Human-like click ${1}"
    ],
    [
        "筛选条件：${X}",
        "Filter: ${1}"
    ],
    [
        "访问页面 ${X}",
        "Visit page ${1}"
    ],
    [
        "${X} 系统网络",
        "${1} System Net"
    ],
    [
        "批准发布${X}",
        "Approve & Publish${1}"
    ],
    [
        "批准执行${X}",
        "Approve & Run${1}"
    ],
    [
        "抓取成功${X}",
        "Scrape succeeded${1}"
    ],
    [
        "匹配 ${X} / ${X} 段",
        "Matched ${1} / ${2} segments"
    ],
    [
        "已解析：${X} · ${X}:${X}",
        "Parsed: ${1} · ${2}:${3}"
    ],
    [
        "已识别：${X}://${X}:${X}",
        "Detected: ${1}://${2}:${3}"
    ],
    [
        "自定义 (${X}, ${X})",
        "Custom (${1}, ${2})"
    ],
    [
        "(${X}s 后刷新)",
        "(refreshes in ${1}s)"
    ],
    [
        "已套用：${X} · ${X}",
        "Applied: ${1} · ${2}"
    ],
    [
        "，失败 ${X} 个。${X}",
        ", ${1} failed. ${2}"
    ],
    [
        "创建中 0/${X}",
        "Creating 0/${1}"
    ],
    [
        "已恢复「${X}」。",
        "Restored \"${1}\"."
    ],
    [
        "已连接 · ${X}",
        "Connected · ${1}"
    ],
    [
        "（${X} 个邮箱）",
        "(${1} emails)"
    ],
    [
        "，失败 ${X} 个",
        ", ${1} failed"
    ],
    [
        "，跳过 ${X} 条",
        ", ${1} skipped"
    ],
    [
        "· 兴趣词：${X}",
        "· Interests: ${1}"
    ],
    [
        "「${X}」已启动",
        "\"${1}\" launched"
    ],
    [
        "创建 ${X} 个${X}",
        "Create ${1} ${2}"
    ],
    [
        "创建中 ${X}/${X}",
        "Creating ${1}/${2}"
    ],
    [
        "匹配 ${X} 条",
        "${1} matches"
    ],
    [
        "完成 ${X} 个${X}",
        "Completed ${1} ${2}"
    ],
    [
        "${X} 个环境",
        "${1} profiles"
    ],
    [
        "${X} 国出口",
        "${1} exit"
    ],
    [
        "不可用：${X}",
        "Unavailable: ${1}"
    ],
    [
        "已复制：${X}",
        "Copied: ${1}"
    ],
    [
        "已进入 ${X}",
        "Entered ${1}"
    ],
    [
        "${X} 个进程",
        "${1} processes"
    ],
    [
        "### [窗口 #${X} `${X}` · ${X} · ${X} ${X}]",
        "### [Window #${1} `${2}` · ${3} · ${4} ${5}]"
    ],
    [
        "${X} API 错误 (HTTP ${X})：${X}",
        "${1} API error (HTTP ${2}): ${3}"
    ],
    [
        "第 ${X} 条 Cookie：${X}",
        "Cookie #${1}: ${2}"
    ],
    [
        "可用：${X} (${X}ms)",
        "Available: ${1} (${2}ms)"
    ],
    [
        "出口 ${X}（${X} · ${X}）",
        "Exit ${1} (${2} · ${3})"
    ],
    [
        "${X} … 共 ${X} 个",
        "${1} … ${2} total"
    ],
    [
        "· 共 ${X} 个",
        "· ${1} total"
    ],
    [
        "· 备注「${X}」",
        "· Note \"${1}\""
    ],
    [
        "第 ${X} 条 ·",
        "#${1} ·"
    ],
    [
        "· 失败 ${X}",
        "· Failed ${1}"
    ],
    [
        "· 账号 ${X}",
        "· Account ${1}"
    ],
    [
        "${X}滚动 ${X}px",
        "${1} scrolled ${2}px"
    ],
    [
        "> 来源：${X}",
        "> Source: ${1}"
    ],
    [
        "按键 · ${X}",
        "Press key · ${1}"
    ],
    [
        "滑动 ${X}px",
        "Swipe ${1}px"
    ],
    [
        "，失败 ${X}",
        ", failed ${1}"
    ],
    [
        "，跳过 ${X}",
        ", skipped ${1}"
    ],
    [
        "等 ${X} 词",
        "and ${1} more terms"
    ],
    [
        "等 ${X} 页",
        "and ${1} more pages"
    ],
    [
        "${X} 节点",
        "${1} node"
    ],
    [
        "${X}同屏 ${X}",
        "${1} Multi-View ${2}"
    ],
    [
        "分组：${X}",
        "Group: ${1}"
    ],
    [
        "成功 ${X}${X}${X}",
        "Succeeded ${1}${2}${3}"
    ],
    [
        "模版 ${X}",
        "Template ${1}"
    ],
    [
        "失败：${X}",
        "Failed: ${1}"
    ],
    [
        "布局：${X}",
        "Layout: ${1}"
    ],
    [
        "打开 ${X}",
        "Open ${1}"
    ],
    [
        "按键 ${X}",
        "Press ${1}"
    ],
    [
        "粉丝 ${X}",
        "Followers ${1}"
    ],
    [
        "访问 ${X}",
        "Visit ${1}"
    ],
    [
        "邮箱 ${X}",
        "Email ${1}"
    ],
    [
        "采集:${X}",
        "Scrape:${1}"
    ],
    [
        "${X}单窗",
        "${1} Single Window"
    ],
    [
        "字体${X}",
        "Fonts: ${1}"
    ],
    [
        "≈ ${X}¥${X} / 单",
        "≈ ${1}¥${2} / order"
    ],
    [
        "${X} · ${X} 店",
        "${1} · ${2} Store"
    ],
    [
        "${X}${X}站 · ${X}${X}${X}",
        "${1}${2} Site · ${3}${4}${5}"
    ],
    [
        "${X}图",
        "${1} images"
    ],
    [
        "${X}站",
        "${1} site"
    ]
];

  const COMPILED_TPLS = EN_TPLS.map(([zhTpl, enTpl]) => {
    const parts = zhTpl.split("${X}");
    const escRe = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    let pattern = "^";
    for (let i = 0; i < parts.length; i++) {
      pattern += escRe(parts[i]);
      if (i < parts.length - 1) {
        const isTrailing = i === parts.length - 2 && parts[parts.length - 1] === "";
        pattern += isTrailing ? "([\\s\\S]+)" : "([\\s\\S]+?)";
      }
    }
    pattern += "$";
    return { re: new RegExp(pattern), enTpl };
  });

  const LANG_INDEX = { en: 0, ja: 1, es: 2 };
  const ZH_CHAR_RE = /[\u4e00-\u9fff]/;
  const REGION_ZH_RE = /^[\u4e00-\u9fff·\s]+\(([A-Z]{2})\)$/;
  const origText = new WeakMap();
  const origAttrs = new WeakMap();
  const ATTRS = ["placeholder", "title", "aria-label"];

  let currentLang = "zh-CN";
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved && SUPPORTED_CODES.has(saved)) currentLang = saved;
  } catch (_) {}

  function formatRegionCode(cc, lang) {
    try {
      const loc = lang === "zh-CN" ? "zh-CN" : lang;
      const name = new Intl.DisplayNames([loc], { type: "region" }).of(cc);
      return name && name !== cc ? `${name} (${cc})` : cc;
    } catch (_) {
      return cc;
    }
  }

  function translateText(src, lang, depth = 0) {
    if (!src || lang === "zh-CN" || depth > 3) return src;
    const trimmed = src.trim();
    if (!trimmed) return src;

    if (EXTRA_DICT[lang]) {
      const extraHit = EXTRA_DICT[lang][trimmed];
      if (extraHit) return src.replace(trimmed, extraHit);
      const enHit = (DICT[trimmed] && DICT[trimmed][0]) || EN_FULL[trimmed];
      if (enHit) return src.replace(trimmed, enHit);
    } else {
      const idx = LANG_INDEX[lang];
      if (idx === undefined) return src;
      const hit = DICT[trimmed];
      if (hit && hit[idx]) {
        return src.replace(trimmed, hit[idx]);
      }
      if (EN_FULL[trimmed]) {
        return src.replace(trimmed, EN_FULL[trimmed]);
      }
    }

    const regMatch = trimmed.match(REGION_ZH_RE);
    if (regMatch) {
      return src.replace(trimmed, formatRegionCode(regMatch[1], lang));
    }

    for (let i = 0; i < PATTERNS.length; i++) {
      const p = PATTERNS[i];
      const m = trimmed.match(p.re);
      if (m) {
        const fn = p[lang] || p.en;
        if (fn) return src.replace(trimmed, fn(...m));
      }
    }

    if (ZH_CHAR_RE.test(trimmed)) {
      for (let i = 0; i < COMPILED_TPLS.length; i++) {
        const ct = COMPILED_TPLS[i];
        const m = trimmed.match(ct.re);
        if (m) {
          const rendered = ct.enTpl.replace(/\$\{(\d+)\}/g, (_, k) => {
            const idx = Number(k);
            const val = m[idx] != null ? m[idx] : "";
            return ZH_CHAR_RE.test(val) ? translateText(val, lang, depth + 1) : val;
          });
          return src.replace(trimmed, rendered);
        }
      }
      const seqMatch = trimmed.match(/^#(\d+)\s+(.+)$/);
      if (seqMatch) {
        const inner = translateText(seqMatch[2], lang, depth + 1);
        if (inner !== seqMatch[2]) return src.replace(trimmed, `#${seqMatch[1]} ${inner}`);
      }
      if (trimmed.includes(" · ")) {
        const parts = trimmed.split(" · ");
        const mapped = parts.map((pt) => translateText(pt, lang, depth + 1));
        if (mapped.some((v, idx) => v !== parts[idx])) {
          return src.replace(trimmed, mapped.join(" · "));
        }
      }
    }
    return src;
  }

  function isSkippedNode(el, forAttr = false) {
    if (!el || el.nodeType !== 1) return false;
    const tag = el.tagName;
    if (tag === "SCRIPT" || tag === "STYLE" || tag === "PRE" || tag === "SVG") {
      return true;
    }
    if (el.hasAttribute("data-no-i18n")) {
      return true;
    }
    if (!forAttr && el.getAttribute("translate") === "no") {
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
        let insideCode = false;
        while (p && p !== root.parentElement) {
          if (p.tagName === "TEXTAREA" || isSkippedNode(p, false)) return NodeFilter.FILTER_REJECT;
          if (p.tagName === "CODE") insideCode = true;
          p = p.parentElement;
        }
        if (insideCode) {
          const entry = origText.get(node);
          const checkStr = entry ? entry.base : node.nodeValue;
          if (!ZH_CHAR_RE.test(checkStr)) return NodeFilter.FILTER_REJECT;
        }
        return NodeFilter.FILTER_ACCEPT;
      },
    });
    let node;
    while ((node = walker.nextNode())) {
      const cur = node.nodeValue;
      let entry = origText.get(node);
      if (!entry || (cur !== entry.last && cur !== entry.base)) {
        entry = { base: cur, last: cur };
        origText.set(node, entry);
      }
      const base = entry.base;
      const trimmedBase = base.trim();
      const next = lang === "zh-CN"
        ? base
        : (trimmedBase === "页" && lang !== "ja" ? "" : translateText(base, lang));
      entry.last = next;
      if (cur !== next) {
        node.nodeValue = next;
      }
    }

    // 2. Attributes (placeholder, title, aria-label)
    const els = root.querySelectorAll ? root.querySelectorAll("[placeholder],[title],[aria-label]") : [];
    for (let i = 0; i < els.length; i++) {
      const el = els[i];
      if (isSkippedNode(el, true)) continue;
      let saved = origAttrs.get(el);
      if (!saved) {
        saved = {};
        origAttrs.set(el, saved);
      }
      for (let j = 0; j < ATTRS.length; j++) {
        const attr = ATTRS[j];
        if (!el.hasAttribute(attr)) continue;
        const curVal = el.getAttribute(attr);
        let entry = saved[attr];
        if (!entry || (curVal !== entry.last && curVal !== entry.base)) {
          entry = { base: curVal, last: curVal };
          saved[attr] = entry;
        }
        const nextVal = lang === "zh-CN" ? entry.base : translateText(entry.base, lang);
        entry.last = nextVal;
        if (curVal !== nextVal) {
          el.setAttribute(attr, nextVal);
        }
      }
    }
  }

  let isApplying = false;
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
    if (isApplying) return;
    isApplying = true;
    try {
      document.documentElement.lang = currentLang;
      if (!origDocTitle && document.title) origDocTitle = document.title;
      if (origDocTitle) {
        document.title = currentLang === "zh-CN" ? origDocTitle : translateText(origDocTitle, currentLang);
      }
      if (document.body) {
        applyToTree(document.body);
      }
      syncSelectors();
    } finally {
      isApplying = false;
    }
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

    const rawWinSeries = winGroup === "platform" ? (win.daily_by_platform || []) : (win.daily_by_profile || []);
    const winSeries = rawWinSeries.map((s) => ({ ...s, label: translateText(String(s.label || ""), currentLang) }));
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
    const tokSeries = ((tokGroup === "model" && rawModels.length) ? rawModels : ioSeries).map((s) => ({
      ...s,
      label: translateText(String(s.label || ""), currentLang),
    }));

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
    renderUsageSummary(lastUsageData || { dates: [], windows: { daily_limit: 20000 }, tokens: {} });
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
      const obs = new MutationObserver(() => {
        if (isApplying || currentLang === "zh-CN") return;
        scheduleApply();
      });
      obs.observe(document.body, {
        childList: true,
        subtree: true,
        characterData: true,
        attributes: true,
        attributeFilter: ATTRS,
      });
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
