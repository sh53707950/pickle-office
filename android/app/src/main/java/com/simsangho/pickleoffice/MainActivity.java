package com.simsangho.pickleoffice;

import android.Manifest;
import android.app.Activity;
import android.app.DownloadManager;
import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.ClipData;
import android.content.ContentValues;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.content.res.Configuration;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import android.view.View;
import android.webkit.CookieManager;
import android.webkit.DownloadListener;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.RemoteViews;
import android.widget.Toast;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;

public class MainActivity extends Activity {
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;
    private static final int FILE_CHOOSER_REQ = 1001;
    private static final int NOTIFY_PERM_REQ = 1002;
    private static final int STORAGE_PERM_REQ = 1003;
    /* 새 메시지 알림 ID — 상시 서비스 유지 알림(KeepAliveService.KEEP_ID=1)과 분리 */
    private static final int MSG_NOTIF_ID = 2001;
    private static final String START_URL = "https://sh53707950.github.io/pickle-office/";
    /* v1.18: 설정 화면에서 고른 "링크를 열 브라우저" 패키지명 저장소 */
    private static final String PREFS_LINK = "po_link";
    private static final String K_LINK_BROWSER = "link_browser_pkg";

    /* 웹에서 넘어온 배경색·명암 (상단 상태바를 앱 배경과 맞추기 위해) */
    private String statusBg = null;
    private boolean statusDark = false;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        try {
            createWebView();
        } catch (Throwable t) {
            Toast.makeText(this, "화면을 열지 못했어요. 앱을 다시 실행해 주세요.", Toast.LENGTH_LONG).show();
            finish();
            return;
        }
        try { KeepAliveService.ensureChannels(this); } catch (Throwable ignored) {}
        requestNotificationPermission();
        requestStoragePermission();
        KeepAliveService.start(this);
    }

    /* WebView 생성·설정을 한 곳으로 모아, 렌더러가 죽었을 때(onRenderProcessGone) 안전하게 다시 만들 수 있게 함 */
    private void createWebView() {
        webView = new WebView(this);
        setContentView(webView);
        applyWebBackground();
        applyStatusBar();

        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setAllowFileAccess(true);
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        /* 사용자 터치 없이도 알람음이 재생되도록 WebView 오디오 잠금 해제 */
        ws.setMediaPlaybackRequiresUserGesture(false);
        /* v1.12: 기기 시스템 테마(라이트/다크) 대응.
           웹(index.html)이 자체 다크 팔레트를 쓰므로 WebView의 자동 다크 변환은 끈다
           (두 번 어두워지면 글자·그림 대비가 깨진다). */
        try {
            if (Build.VERSION.SDK_INT >= 33) ws.setAlgorithmicDarkeningAllowed(false);
        } catch (Throwable ignored) {
        }

        /* 새 대화가 오면 잠금화면에도 미리보기 알림을 띄우는 JS 브리지 + 파일 저장 브리지 */
        webView.addJavascriptInterface(new AndroidBridge(), "AndroidBridge");

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                try {
                    if (filePathCallback != null) {
                        filePathCallback.onReceiveValue(null);
                    }
                    filePathCallback = callback;
                    // v1.23: 기기의 모든 파일을 고를 수 있게 한다.
                    // params.createIntent() 는 웹의 accept(예: image, video, pdf)만 보여 주고
                    // 그 밖의 확장자는 시스템 선택기에서 아예 숨겨졌다.
                    // ACTION_OPEN_DOCUMENT + 전체 MIME(all files) 로 열어 Downloads, SD카드 등
                    // 기기의 모든 파일을 표시한다.
                    Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                    intent.addCategory(Intent.CATEGORY_OPENABLE);
                    intent.setType("*/*");
                    String[] accept = null;
                    try { accept = params.getAcceptTypes(); } catch (Throwable ignored) {}
                    boolean imageOnly = false;
                    if (accept != null && accept.length > 0 && accept.length < 3) {
                        imageOnly = true;
                        for (String a : accept) {
                            if (a == null || !a.toLowerCase(java.util.Locale.ROOT).startsWith("image/")) { imageOnly = false; break; }
                        }
                    }
                    if (imageOnly) intent.setType("image/*");   /* 카메라 촬영(image/* + capture) 입력만 이미지로 좁힘 */
                    /* 여러 파일 선택 모드면 시스템 선택기에 다중 선택 허용을 명시 */
                    if (params.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE) {
                        intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, true);
                    }
                    startActivityForResult(intent, FILE_CHOOSER_REQ);
                    return true;
                } catch (Throwable e) {
                    /* 선택기를 열지 못해도 앱이 죽지 않게: 웹에는 빈 결과를 돌려줍니다 */
                    try {
                        if (filePathCallback != null) filePathCallback.onReceiveValue(null);
                    } catch (Throwable ignored) {}
                    filePathCallback = null;
                    Toast.makeText(MainActivity.this, "파일 선택기를 열지 못했어요", Toast.LENGTH_SHORT).show();
                    return false;
                }
            }
        });
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return handleExternalUrl(request);
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, String url) {
                try {
                    return handleExternalUrlString(url);
                } catch (Throwable t) {
                    return true;
                }
            }

            /* 메모리 부족 등으로 WebView 렌더러가 죽으면 앱 전체가 튕기지 않고 WebView만 다시 만듭니다 */
            @Override
            public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                return recoverWebView();
            }
        });

        /* v1.18: WebView 는 기본적으로 다운로드를 처리하지 않는다.
           공지사항의 .apk 처럼 <a download>·Content-Disposition 으로 내려오는 파일을
           Android 다운로드 관리자로 넘겨 Downloads 폴더에 저장한다(true = 처리함). */
        webView.setDownloadListener(new DownloadListener() {
            @Override
            public void onDownloadStart(String url, String userAgent, String contentDisposition,
                                        String mimeType, long contentLength) {
                try {
                    if (url == null) return;
                    String u = url.trim().toLowerCase(Locale.ROOT);
                    if (u.startsWith("http://") || u.startsWith("https://")) {
                        downloadLink(url.trim(), userAgent, contentDisposition, mimeType);
                    } else {
                        /* blob:·data: 등은 다운로드 관리자가 받을 수 없어 외부 앱으로 넘긴다 */
                        openExternal(Uri.parse(url));
                    }
                } catch (Throwable ignored) {
                }
            }
        });

        webView.loadUrl(START_URL);
    }

    /* v1.18: 앱 안에서 처리할 주소(비서실·Firebase·Google 로그인)인지
       — .apk 파일은 내부로 보지 않고 외부(선택한 브라우저)로 넘겨 내려받게 한다 */
    private boolean isInternalHost(Uri uri) {
        if (uri == null) return false;
        String path = uri.getPath() != null ? uri.getPath().toLowerCase(Locale.ROOT) : "";
        if (path.endsWith(".apk")) return false;
        String host = uri.getHost() != null ? uri.getHost() : "";
        return host.equals("sh53707950.github.io") || host.endsWith("firebaseapp.com")
                || host.endsWith("google.com") || host.endsWith("gstatic.com");
    }

    /* v1.18: 내려받을 파일 이름 추정 (Content-Disposition → URL 마지막 조각 → mime) */
    private String guessDownloadName(String url, String contentDisposition, String mimeType) {
        try {
            if (contentDisposition != null) {
                String fn = null;
                int i = contentDisposition.toLowerCase(Locale.ROOT).indexOf("filename=");
                if (i >= 0) {
                    fn = contentDisposition.substring(i + 9).trim();
                    int semi = fn.indexOf(';');
                    if (semi > 0) fn = fn.substring(0, semi);
                    fn = fn.replace("\"", "").trim();
                }
                if (fn != null && !fn.isEmpty()) return safeFileName(Uri.decode(fn));
            }
            String last = Uri.parse(url).getLastPathSegment();
            if (last != null && !last.trim().isEmpty()) return safeFileName(Uri.decode(last));
        } catch (Throwable ignored) {
        }
        String ext = (mimeType != null && mimeType.contains("android.package")) ? ".apk" : "";
        return safeFileName("pickle-download" + ext);
    }

    /* v1.18: WebView 다운로드를 Android 다운로드 관리자에 맡긴다.
       저장 위치는 지정하지 않는 것이 기본(공용 Downloads)이고, 같은 이름이 있으면 시스템이 번호를 붙여 준다. */
    private void downloadLink(final String url, final String userAgent,
                              final String contentDisposition, final String mimeType) {
        try {
            DownloadManager.Request req = new DownloadManager.Request(Uri.parse(url));
            String mime = (mimeType == null || mimeType.trim().isEmpty())
                    ? "application/vnd.android.package-archive" : mimeType.trim();
            String name = guessDownloadName(url, contentDisposition, mime);
            req.setMimeType(mime);
            req.setTitle(name);
            req.setDescription("HO그룹 총괄비서실에서 내려받는 중");
            req.setNotificationVisibility(DownloadManager.Request.VISIBILITY_VISIBLE_NOTIFY_COMPLETED);
            if (userAgent != null && !userAgent.isEmpty()) {
                req.addRequestHeader("User-Agent", userAgent);
            }
            try {
                String cookie = CookieManager.getInstance().getCookie(url);
                if (cookie != null && !cookie.isEmpty()) req.addRequestHeader("Cookie", cookie);
            } catch (Throwable ignored) {
            }
            DownloadManager dm = (DownloadManager) getSystemService(DOWNLOAD_SERVICE);
            if (dm == null) {
                openExternal(Uri.parse(url));
                return;
            }
            dm.enqueue(req);
            Toast.makeText(this, "내려받는 중 · " + name + " (알림을 내려 확인하세요)", Toast.LENGTH_LONG).show();
        } catch (Throwable t) {
            /* 다운로드 관리자를 못 쓰면 브라우저로 열어 받게 한다 */
            try { openExternal(Uri.parse(url)); } catch (Throwable ignored) {}
        }
    }

    /* v1.18: 위험 스킴 차단 (javascript: · file: · intent: 등은 열지 않는다) */
    private static boolean isDangerousScheme(String scheme) {
        if (scheme == null) return true;
        String s = scheme.toLowerCase(Locale.ROOT);
        return s.equals("javascript") || s.equals("file") || s.equals("content")
                || s.equals("data") || s.equals("blob") || s.equals("about") || s.equals("intent");
    }

    /* v1.18: 설정에서 고른 브라우저 패키지 (없으면 빈 문자열 = 시스템 기본) */
    private String selectedBrowser() {
        try {
            SharedPreferences sp = getSharedPreferences(PREFS_LINK, MODE_PRIVATE);
            String p = sp.getString(K_LINK_BROWSER, "");
            return p == null ? "" : p;
        } catch (Throwable t) {
            return "";
        }
    }

    /* 설치된 브라우저 앱 목록 → JSON 문자열 [{pkg,label,def}]
       (http(s) 링크를 열 수 있는 앱만. Android 11+ 패키지 가시성은 매니페스트 <queries>로 허용) */
    private String installedBrowsersJson() {
        JSONArray arr = new JSONArray();
        try {
            PackageManager pm = getPackageManager();
            Intent probe = new Intent(Intent.ACTION_VIEW, Uri.parse("https://example.com/"));
            probe.addCategory(Intent.CATEGORY_BROWSABLE);
            String defPkg = "";
            try {
                ResolveInfo def = pm.resolveActivity(probe, 0);
                if (def != null && def.activityInfo != null && def.activityInfo.packageName != null) {
                    defPkg = def.activityInfo.packageName;
                }
            } catch (Throwable ignored) {
            }
            List<ResolveInfo> list = pm.queryIntentActivities(probe, 0);
            Set<String> seen = new HashSet<String>();
            List<JSONObject> found = new ArrayList<JSONObject>();
            for (ResolveInfo ri : list) {
                if (ri == null || ri.activityInfo == null || ri.activityInfo.packageName == null) continue;
                String pkg = ri.activityInfo.packageName;
                if (pkg.equals(getPackageName()) || !seen.add(pkg)) continue;
                CharSequence lb = null;
                try {
                    lb = ri.loadLabel(pm);
                } catch (Throwable ignored) {
                }
                String label = (lb == null || lb.length() == 0) ? pkg : lb.toString();
                JSONObject o = new JSONObject();
                try {
                    o.put("pkg", pkg);
                    o.put("label", label);
                    o.put("def", pkg.equals(defPkg));
                } catch (Throwable ignored) {
                }
                found.add(o);
            }
            /* 이름순 정렬 — 다시 열어도 목록 순서가 같게 */
            Collections.sort(found, new Comparator<JSONObject>() {
                @Override
                public int compare(JSONObject a, JSONObject b) {
                    return a.optString("label").compareToIgnoreCase(b.optString("label"));
                }
            });
            for (JSONObject o : found) arr.put(o);
        } catch (Throwable ignored) {
        }
        return arr.toString();
    }

    /* 고른 패키지가 지금도 설치된 브라우저인지 확인 (지워졌으면 저장을 받지 않는다) */
    private boolean isBrowserPackage(String pkg) {
        if (pkg == null || pkg.trim().isEmpty()) return false;
        try {
            JSONArray arr = new JSONArray(installedBrowsersJson());
            for (int i = 0; i < arr.length(); i++) {
                JSONObject o = arr.optJSONObject(i);
                if (o != null && pkg.equals(o.optString("pkg"))) return true;
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    /* v1.18: 외부 주소 열기 — http(s)는 설정에서 고른 브라우저로, 없거나 실패하면 시스템 기본으로.
       위험 스킴은 열지 않는다. */
    private void openExternal(Uri uri) {
        if (uri == null) return;
        String scheme = uri.getScheme();
        if (scheme == null) return;
        String s = scheme.toLowerCase(Locale.ROOT);
        if (s.equals("http") || s.equals("https")) {
            String pkg = selectedBrowser();
            if (!pkg.isEmpty()) {
                try {
                    Intent scoped = new Intent(Intent.ACTION_VIEW, uri);
                    scoped.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                    scoped.setPackage(pkg);
                    startActivity(scoped);
                    return;
                } catch (Throwable t) {
                    /* 미설치·열기 실패 → 아래 시스템 기본 브라우저로 폴백 */
                }
            }
            try {
                Intent i = new Intent(Intent.ACTION_VIEW, uri);
                i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(i);
            } catch (Throwable ignored) {
            }
            return;
        }
        if (isDangerousScheme(s)) return;
        try {
            Intent i = new Intent(Intent.ACTION_VIEW, uri);
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            startActivity(i);
        } catch (Throwable ignored) {
        }
    }

    private boolean handleExternalUrl(WebResourceRequest request) {
        try {
            Uri uri = request.getUrl();
            if (isInternalHost(uri)) return false;
            openExternal(uri);
            return true;
        } catch (Throwable t) {
            return true;   /* 외부 앱을 열지 못해도 앱이 죽지 않게 */
        }
    }

    private boolean handleExternalUrlString(String url) {
        try {
            Uri uri = Uri.parse(url);
            if (isInternalHost(uri)) return false;
            openExternal(uri);
            return true;
        } catch (Throwable t) {
            return true;
        }
    }

    /* 죽은 WebView를 치우고 새 WebView로 복구 (true = 앱을 종료하지 않고 처리함) */
    private boolean recoverWebView() {
        try {
            if (webView != null) {
                try { webView.setVisibility(View.GONE); } catch (Throwable ignored) {}
                try {
                    android.view.ViewGroup parent = (android.view.ViewGroup) webView.getParent();
                    if (parent != null) parent.removeView(webView);
                } catch (Throwable ignored) {}
                try { webView.destroy(); } catch (Throwable ignored) {}
            }
        } catch (Throwable ignored) {
        }
        webView = null;
        try {
            createWebView();
            Toast.makeText(this, "화면을 다시 불러왔어요", Toast.LENGTH_SHORT).show();
            return true;
        } catch (Throwable t) {
            return false;
        }
    }

    private void requestNotificationPermission() {
        try {
            if (Build.VERSION.SDK_INT >= 33
                    && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, NOTIFY_PERM_REQ);
            }
        } catch (Throwable ignored) {
        }
    }

    /* 안드로이드 9 이하에서는 공용 Downloads 폴더 저장에 저장소 권한이 필요합니다. */
    private void requestStoragePermission() {
        try {
            if (Build.VERSION.SDK_INT >= 23 && Build.VERSION.SDK_INT < 29
                    && checkSelfPermission(Manifest.permission.WRITE_EXTERNAL_STORAGE) != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(new String[]{Manifest.permission.WRITE_EXTERNAL_STORAGE}, STORAGE_PERM_REQ);
            }
        } catch (Throwable ignored) {
        }
    }

    /* v1.12: 페이지가 그려지기 전(콜드 스타트) WebView 바탕색 — 기기 테마에 맞춰 흰색/검은색 번쩍임을 없앤다 */
    private void applyWebBackground() {
        try {
            if (webView == null) return;
            int bg = getColor(R.color.po_web_bg);
            webView.setBackgroundColor(bg);
        } catch (Throwable ignored) {
        }
    }

    /* 상단 상태바: 앱 배경과 같은 색 + 배경 명암에 대비되는 아이콘/시계 색상 */
    private void applyStatusBar() {
        try {
            boolean night = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK)
                    == Configuration.UI_MODE_NIGHT_YES;
            int bg;
            boolean dark;
            if (statusBg != null) {
                try {
                    bg = Color.parseColor(statusBg.startsWith("#") ? statusBg : ("#" + statusBg));
                } catch (Throwable t) {
                    bg = night ? 0xFF14100C : 0xFFFAF5EC;
                }
                dark = statusDark;
            } else {
                bg = night ? 0xFF14100C : 0xFFFAF5EC;
                dark = night;
            }
            getWindow().setStatusBarColor(bg);
            View dv = getWindow().getDecorView();
            int flags = dv.getSystemUiVisibility();
            if (dark) {
                flags &= ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;   /* 어두운 배경 → 밝은 아이콘 */
            } else {
                flags |= View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR;    /* 밝은 배경 → 어두운 아이콘 */
            }
            dv.setSystemUiVisibility(flags);
        } catch (Throwable ignored) {
        }
    }

    @Override
    public void onConfigurationChanged(Configuration newConfig) {
        super.onConfigurationChanged(newConfig);
        /* v1.12: 실행 중 기기 테마(라이트↔다크)가 바뀌어도 액티비티를 다시 만들지 않고
           상태바·WebView 바탕색을 새 테마에 맞춘다. 웹 화면 색은 웹의 CSS 미디어 쿼리가 알아서 바뀐다. */
        applyWebBackground();
        applyStatusBar();
        if (webView != null) {
            webView.evaluateJavascript("try{(function(){var f=window.pushThemeToAndroid;if(typeof f==='function')f();})()}catch(e){}", null);
        }
    }

    @Override
    protected void onResume() {
        super.onResume();
        applyStatusBar();
        /* 앱으로 돌아오면(알림 탭 포함) 남아 있던 새 메시지 알림을 즉시 지움 */
        KeepAliveService.cancelMessageNotifications(this);
        if (webView != null) {
            webView.evaluateJavascript("window.poSetNativeForeground&&window.poSetNativeForeground(true);", null);
        }
    }

    @Override
    protected void onPause() {
        if (webView != null) {
            webView.evaluateJavascript("window.poSetNativeForeground&&window.poSetNativeForeground(false);", null);
        }
        super.onPause();
    }

    public class AndroidBridge {
        /* index.html에서 새 메시지를 받을 때 호출:
           window.AndroidBridge.notifyNewMessage(발신자, 내용, 알람소리ON여부)
           → 잠금화면에도 발신자·내용 미리보기가 보이는 고중요도 알림.
             soundEnabled=false 이면 미리보기만 보이고 소리·진동은 울리지 않습니다. */
        @JavascriptInterface
        public void notifyNewMessage(String sender, String text, boolean soundEnabled) {
            try {
                showMessageNotification(sender, text, soundEnabled);
            } catch (Throwable ignored) {
            }
        }

        @JavascriptInterface
        public void requestNotificationPermission() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    MainActivity.this.requestNotificationPermission();
                }
            });
        }

        /* 웹이 계산한 배경색(hex)·명암을 상태바에 반영 */
        @JavascriptInterface
        public void setTheme(final String bgHex, final boolean darkBackground) {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    statusBg = bgHex;
                    statusDark = darkBackground;
                    applyStatusBar();
                }
            });
        }

        /* 채팅 화면 진입·포그라운드 복귀 시 남은 새 메시지 알림 제거 */
        @JavascriptInterface
        public void clearMessageNotification() {
            runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    KeepAliveService.cancelMessageNotifications(MainActivity.this);
                }
            });
        }

        /* ===== v1.18: 설정 — 링크를 열 브라우저 ===== */
        @JavascriptInterface
        public String getLinkBrowsers() {
            try {
                return installedBrowsersJson();
            } catch (Throwable t) {
                return "[]";
            }
        }

        @JavascriptInterface
        public String getLinkBrowser() {
            return selectedBrowser();
        }

        /* pkg="" 이면 시스템 기본 브라우저. 설치된 브라우저가 아니면 false */
        @JavascriptInterface
        public boolean setLinkBrowser(String pkg) {
            try {
                String p = (pkg == null) ? "" : pkg.trim();
                if (!p.isEmpty() && !isBrowserPackage(p)) return false;
                SharedPreferences sp = getSharedPreferences(PREFS_LINK, MODE_PRIVATE);
                sp.edit().putString(K_LINK_BROWSER, p).apply();
                return true;
            } catch (Throwable t) {
                return false;
            }
        }

        /* 웹에서 링크를 눌렀을 때 — http(s)만 고른 브라우저로 연다 */
        @JavascriptInterface
        public boolean openExternalLink(final String url) {
            try {
                if (url == null) return false;
                final String u = url.trim();
                Uri uri = Uri.parse(u);
                String scheme = uri.getScheme();
                if (scheme == null) return false;
                String s = scheme.toLowerCase(Locale.ROOT);
                if (!s.equals("http") && !s.equals("https")) return false;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        openExternal(Uri.parse(u));
                    }
                });
                return true;
            } catch (Throwable t) {
                return false;
            }
        }

        /* 첨부 이미지·파일을 기기 Downloads 폴더에 저장 (웹 DataURL 다운로드 대체) */
        @JavascriptInterface
        public void saveBase64File(String filename, String mimeType, String base64Data) {
            try {
                downloadBase64File(filename, mimeType, base64Data);
            } catch (Throwable ignored) {
            }
        }
    }

    private String safeFileName(String raw) {
        String name = (raw == null || raw.trim().isEmpty()) ? "pickle-file" : raw.trim();
        name = name.replaceAll("[\\\\/:*?\"<>|\\r\\n\\t]", "_");
        if (name.length() > 120) {
            String ext = "";
            int dot = name.lastIndexOf('.');
            if (dot > 0 && dot > name.length() - 8) ext = name.substring(dot);
            name = name.substring(0, Math.max(1, 120 - ext.length())) + ext;
        }
        return name;
    }

    private void downloadBase64File(final String rawName, final String rawMime, final String rawData) {
        final String name = safeFileName(rawName);
        final String mime = (rawMime == null || rawMime.trim().isEmpty())
                ? "application/octet-stream" : rawMime.trim();
        String data = rawData == null ? "" : rawData;
        int comma = data.indexOf("base64,");
        if (comma >= 0) data = data.substring(comma + 7);
        final String b64 = data;
        new Thread(new Runnable() {
            @Override
            public void run() {
                boolean ok = false;
                String detail = "";
                try {
                    byte[] bytes = Base64.decode(b64, Base64.DEFAULT);
                    if (Build.VERSION.SDK_INT >= 29) {
                        ContentValues cv = new ContentValues();
                        cv.put(MediaStore.MediaColumns.DISPLAY_NAME, name);
                        cv.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                        cv.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                        cv.put(MediaStore.MediaColumns.IS_PENDING, 1);
                        Uri uri = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, cv);
                        if (uri != null) {
                            OutputStream os = getContentResolver().openOutputStream(uri);
                            if (os != null) {
                                os.write(bytes);
                                os.close();
                            }
                            cv.clear();
                            cv.put(MediaStore.MediaColumns.IS_PENDING, 0);
                            getContentResolver().update(uri, cv, null, null);
                            ok = true;
                        }
                    } else {
                        File dir = Environment.getExternalStoragePublicDirectory(Environment.DIRECTORY_DOWNLOADS);
                        if (dir != null && !dir.exists()) dir.mkdirs();
                        File f = new File(dir, name);
                        FileOutputStream fos = new FileOutputStream(f);
                        fos.write(bytes);
                        fos.close();
                        ok = true;
                    }
                } catch (Throwable t) {
                    detail = (t.getMessage() == null) ? "" : t.getMessage();
                }
                final boolean success = ok;
                final String err = detail;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        String msg = success
                                ? ("다운로드 폴더에 저장했어요 · " + name)
                                : ("저장하지 못했어요" + (err.isEmpty() ? "" : (" · " + err)));
                        Toast.makeText(MainActivity.this, msg, Toast.LENGTH_LONG).show();
                    }
                });
            }
        }).start();
    }

    private void showMessageNotification(String sender, String text, boolean soundEnabled) {
        String who = (sender == null || sender.trim().isEmpty()) ? "새 메시지" : sender.trim();
        String body = (text == null) ? "" : text;

        Intent open = new Intent(this, MainActivity.class);
        open.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pi = PendingIntent.getActivity(this, 0, open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        String channelId = soundEnabled ? KeepAliveService.CH_SOUND : KeepAliveService.CH_SILENT;
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            b = new Notification.Builder(this, channelId);
        } else {
            b = new Notification.Builder(this);
        }
        b.setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle("HO그룹 총괄비서실 · " + who)
                .setContentText(body)
                .setContentIntent(pi)
                .setAutoCancel(true)
                .setOnlyAlertOnce(false)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setCategory(Notification.CATEGORY_MESSAGE)
                .setPriority(soundEnabled ? Notification.PRIORITY_HIGH : Notification.PRIORITY_LOW);

        /* 본문은 기본 한 줄, 화면 폭을 넘으면 말줄임 없이 자동 줄바꿈.
           사용자 지정 레이아웃(singleLine=false, maxLines 해제)을 우선 적용하고 실패하면 BigTextStyle. */
        boolean custom = false;
        try {
            RemoteViews rv = new RemoteViews(getPackageName(), R.layout.notif_message);
            rv.setTextViewText(R.id.nm_title, "HO그룹 총괄비서실 · " + who);
            rv.setTextViewText(R.id.nm_text, body);
            b.setStyle(new Notification.DecoratedCustomViewStyle())
                    .setCustomContentView(rv)
                    .setCustomBigContentView(rv);
            custom = true;
        } catch (Throwable ignored) {
        }
        if (!custom) {
            b.setStyle(new Notification.BigTextStyle().bigText(body));
        }

        /* API 26+ 는 위에서 고른 채널(소리/무음)이 소리·진동을 결정합니다 */
        if (Build.VERSION.SDK_INT < 26) {
            if (soundEnabled) {
                b.setDefaults(Notification.DEFAULT_SOUND | Notification.DEFAULT_VIBRATE);
            } else {
                b.setSound(null);
                b.setVibrate(null);
                b.setDefaults(0);
            }
        }

        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm == null) return;
        /* 같은 ID를 쓰면 최신 알림 하나만 남고, 읽음 처리·탭·onResume에서 한 번에 지워집니다. */
        nm.notify(MSG_NOTIF_ID, b.build());
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_CHOOSER_REQ) {
            try {
                if (filePathCallback != null) {
                    Uri[] results = null;
                    if (resultCode == Activity.RESULT_OK && data != null) {
                        ClipData clip = data.getClipData();
                        if (clip != null && clip.getItemCount() > 0) {
                            results = new Uri[clip.getItemCount()];
                            for (int i = 0; i < clip.getItemCount(); i++) {
                                results[i] = clip.getItemAt(i).getUri();
                            }
                        } else if (data.getData() != null) {
                            results = new Uri[]{data.getData()};
                        }
                    }
                    filePathCallback.onReceiveValue(results);
                }
            } catch (Throwable ignored) {
            } finally {
                filePathCallback = null;
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    /* 시스템 뒤로가기: 열린 첨부 이미지 뷰어·메시지 팝업·모달을 먼저 닫고,
       닫을 것이 없을 때만 WebView 기록을 거슬러 가거나 앱을 종료합니다. */
    @Override
    public void onBackPressed() {
        if (webView == null) {
            super.onBackPressed();
            return;
        }
        try {
            webView.evaluateJavascript("(window.poHandleBack&&window.poHandleBack())?1:0", new ValueCallback<String>() {
                @Override
                public void onReceiveValue(String value) {
                    boolean handled = value != null && value.indexOf('1') >= 0;
                    if (handled) return;
                    if (webView.canGoBack()) {
                        webView.goBack();
                    } else {
                        doDefaultBack();
                    }
                }
            });
        } catch (Throwable t) {
            if (webView.canGoBack()) webView.goBack(); else doDefaultBack();
        }
    }

    /* 웹이 처리하지 않은 뒤로가기의 기본 동작(앱 종료) */
    private void doDefaultBack() {
        super.onBackPressed();
    }
}
