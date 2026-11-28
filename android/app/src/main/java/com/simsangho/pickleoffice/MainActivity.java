package com.simsangho.pickleoffice;

import android.Manifest;
import android.app.Activity;
import android.app.Notification;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.webkit.JavascriptInterface;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;

public class MainActivity extends Activity {
    private WebView webView;
    private ValueCallback<Uri[]> filePathCallback;
    private static final int FILE_CHOOSER_REQ = 1001;
    private static final int NOTIFY_PERM_REQ = 1002;
    private static final String START_URL = "https://sh53707950.github.io/pickle-office/";
    private int msgSeq = 100;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        webView = new WebView(this);
        setContentView(webView);

        WebSettings ws = webView.getSettings();
        ws.setJavaScriptEnabled(true);
        ws.setDomStorageEnabled(true);
        ws.setDatabaseEnabled(true);
        ws.setAllowFileAccess(true);
        ws.setCacheMode(WebSettings.LOAD_DEFAULT);
        /* 사용자 터치 없이도 알람음이 재생되도록 WebView 오디오 잠금 해제 */
        ws.setMediaPlaybackRequiresUserGesture(false);

        /* 새 대화가 오면 잠금화면에도 미리보기 알림을 띄우는 JS 브리지 */
        webView.addJavascriptInterface(new AndroidBridge(), "AndroidBridge");

        webView.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback, FileChooserParams params) {
                if (filePathCallback != null) {
                    filePathCallback.onReceiveValue(null);
                }
                filePathCallback = callback;
                try {
                    Intent intent = params.createIntent();
                    startActivityForResult(intent, FILE_CHOOSER_REQ);
                } catch (Exception e) {
                    filePathCallback = null;
                    return false;
                }
                return true;
            }
        });
        webView.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri uri = request.getUrl();
                String host = uri.getHost() != null ? uri.getHost() : "";
                if (host.equals("sh53707950.github.io") || host.endsWith("firebaseapp.com")
                        || host.endsWith("google.com") || host.endsWith("gstatic.com")) {
                    return false;
                }
                startActivity(new Intent(Intent.ACTION_VIEW, uri));
                return true;
            }
        });

        KeepAliveService.ensureChannels(this);
        requestNotificationPermission();
        KeepAliveService.start(this);

        webView.loadUrl(START_URL);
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
                .setContentTitle("합동 비서실 · " + who)
                .setContentText(body)
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setContentIntent(pi)
                .setAutoCancel(true)
                .setOnlyAlertOnce(false)
                .setVisibility(Notification.VISIBILITY_PUBLIC)
                .setCategory(Notification.CATEGORY_MESSAGE)
                .setPriority(soundEnabled ? Notification.PRIORITY_HIGH : Notification.PRIORITY_LOW);

        if (Build.VERSION.SDK_INT >= 26) {
            /* 채널이 소리·진동을 결정: 소리 OFF면 무음 채널 사용 (미리보기는 그대로) */
            if (!soundEnabled) {
                b.setSilent(true);
            }
        } else if (soundEnabled) {
            b.setDefaults(Notification.DEFAULT_SOUND | Notification.DEFAULT_VIBRATE);
        } else {
            b.setSound(null);
            b.setVibrate(null);
            b.setDefaults(0);
        }

        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (nm == null) return;
        if (msgSeq > 9000) msgSeq = 100;
        nm.notify(msgSeq++, b.build());
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode == FILE_CHOOSER_REQ) {
            if (filePathCallback != null) {
                Uri[] results = WebChromeClient.FileChooserParams.parseResult(resultCode, data);
                filePathCallback.onReceiveValue(results);
                filePathCallback = null;
            }
            return;
        }
        super.onActivityResult(requestCode, resultCode, data);
    }

    @Override
    public void onBackPressed() {
        if (webView != null && webView.canGoBack()) {
            webView.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
