package com.simsangho.pickleoffice;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;

/**
 * 화면이 꺼져 있어도 WebView의 Firebase 실시간 연결이 끊기지 않도록 유지하는 포그라운드 서비스.
 * - 새 메시지 알림 채널(소리 / 무음)을 만들고, 잠금화면 미리보기(VISIBILITY_PUBLIC)를 허용합니다.
 * - 배터리 절약을 위해 WakeLock은 10분짜리로 잡고 9분마다 갱신합니다.
 */
public class KeepAliveService extends Service {
    public static final String CH_SOUND = "office_msg_sound";
    public static final String CH_SILENT = "office_msg_silent";
    private static final String CH_KEEP = "office_keepalive";
    private static final int KEEP_ID = 1;
    /* 새 메시지 알림 ID — 상시 유지 알림(KEEP_ID=1)과 반드시 분리합니다.
       읽음 처리(탭·onResume·채팅 화면 진입) 시 이 ID만 취소합니다. */
    public static final int MSG_NOTIF_ID = 2001;
    private static final long WAKELOCK_MS = 10 * 60 * 1000L;
    private static final long RENEW_MS = 9 * 60 * 1000L;

    /** 남아 있는 새 메시지 알림을 모두 지웁니다 (setAutoCancel 알림의 읽음 처리 보조). */
    public static void cancelMessageNotifications(Context ctx) {
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm != null) nm.cancel(MSG_NOTIF_ID);
        } catch (Throwable ignored) {
        }
    }

    private PowerManager.WakeLock wakeLock;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private final Runnable renew = new Runnable() {
        @Override
        public void run() {
            acquireWake();
            handler.postDelayed(this, RENEW_MS);
        }
    };

    public static void start(Context ctx) {
        try {
            Intent i = new Intent(ctx, KeepAliveService.class);
            if (Build.VERSION.SDK_INT >= 26) {
                ctx.startForegroundService(i);
            } else {
                ctx.startService(i);
            }
        } catch (Throwable ignored) {
        }
    }

    public static void ensureChannels(Context ctx) {
        if (Build.VERSION.SDK_INT < 26) return;
        try {
            NotificationManager nm = (NotificationManager) ctx.getSystemService(Context.NOTIFICATION_SERVICE);
            if (nm == null) return;

            NotificationChannel keep = new NotificationChannel(CH_KEEP, "비서실 연결 유지", NotificationManager.IMPORTANCE_MIN);
            keep.setDescription("화면이 꺼져도 새 메시지를 받도록 연결을 유지합니다.");
            keep.setShowBadge(false);
            nm.createNotificationChannel(keep);

            NotificationChannel sound = new NotificationChannel(CH_SOUND, "새 메시지 (소리)", NotificationManager.IMPORTANCE_HIGH);
            sound.setDescription("HO그룹 총괄비서실 새 메시지 알림 · 소리와 진동");
            sound.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            sound.enableVibration(true);
            sound.setVibrationPattern(new long[]{0, 250, 150, 250});
            nm.createNotificationChannel(sound);

            NotificationChannel silent = new NotificationChannel(CH_SILENT, "새 메시지 (무음)", NotificationManager.IMPORTANCE_HIGH);
            silent.setDescription("HO그룹 총괄비서실 새 메시지 알림 · 미리보기만, 소리 없음");
            silent.setLockscreenVisibility(Notification.VISIBILITY_PUBLIC);
            silent.setSound(null, null);
            silent.enableVibration(false);
            nm.createNotificationChannel(silent);
        } catch (Throwable ignored) {
            /* 채널 생성 실패(권한·시스템 제한)는 조용히 넘기고 서비스는 계속 동작 */
        }
    }

    @Override
    public void onCreate() {
        super.onCreate();
        try {
            ensureChannels(this);
        } catch (Throwable ignored) {
        }
        /* 포그라운드 진입 실패(Android 12+ 백그라운드 시작 제한, 알림 권한 없음 등)로 앱이 죽지 않게 방어 */
        try {
            startForeground(KEEP_ID, buildKeepNotification());
        } catch (Throwable t) {
            try { stopSelf(); } catch (Throwable ignored) {}
            return;
        }
        acquireWake();
        try { handler.postDelayed(renew, RENEW_MS); } catch (Throwable ignored) {}
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        /* 앱을 닫으면 시스템이 백그라운드에서 자동 재시작하지 않도록 NOT_STICKY */
        try {
            acquireWake();
        } catch (Throwable ignored) {
        }
        return START_NOT_STICKY;
    }

    /* Android 14/15: dataSync 포그라운드 서비스의 6시간 제한 초과 시 시스템이 호출합니다.
       (compileSdk 34 에는 아직 정의가 없어 @Override 없이 둡니다 — API 35 기기에서만 호출됨) */
    public void onTimeout(int startId) {
        try { stopSelf(startId); } catch (Throwable ignored) {}
    }

    public void onTimeout(int startId, int fgsType) {
        try { stopSelf(startId); } catch (Throwable ignored) {}
    }

    private Notification buildKeepNotification() {
        Intent open = new Intent(this, MainActivity.class);
        open.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(this, 0, open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);

        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            b = new Notification.Builder(this, CH_KEEP);
        } else {
            b = new Notification.Builder(this);
        }
        b.setSmallIcon(R.mipmap.ic_launcher)
                .setContentTitle("HO그룹 총괄비서실")
                .setContentText("새 메시지 알림 연결 유지 중")
                .setContentIntent(pi)
                .setOngoing(true)
                .setShowWhen(false)
                .setPriority(Notification.PRIORITY_MIN);
        return b.build();
    }

    private void acquireWake() {
        try {
            PowerManager pm = (PowerManager) getSystemService(Context.POWER_SERVICE);
            if (pm == null) return;
            if (wakeLock == null) {
                wakeLock = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "pickleoffice:keepalive");
                wakeLock.setReferenceCounted(false);
            }
            if (!wakeLock.isHeld()) {
                wakeLock.acquire(WAKELOCK_MS);
            }
        } catch (Throwable ignored) {
        }
    }

    @Override
    public void onDestroy() {
        handler.removeCallbacks(renew);
        try {
            if (wakeLock != null && wakeLock.isHeld()) wakeLock.release();
        } catch (Throwable ignored) {
        }
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) {
        return null;
    }
}
