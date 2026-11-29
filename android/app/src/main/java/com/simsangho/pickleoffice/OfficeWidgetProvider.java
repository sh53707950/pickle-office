package com.simsangho.pickleoffice;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.widget.RemoteViews;

public class OfficeWidgetProvider extends AppWidgetProvider {
    public static final String PREFS_NAME = "po_widget";

    public static void saveState(
            Context ctx,
            String orbiaStatus,
            String iruviaStatus,
            String lastSender,
            String lastText,
            String lastTime,
            String todaySchedule
    ) {
        SharedPreferences.Editor ed = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).edit();
        if (orbiaStatus != null && !orbiaStatus.trim().isEmpty()) {
            ed.putString("orbiaStatus", orbiaStatus.trim());
        }
        if (iruviaStatus != null && !iruviaStatus.trim().isEmpty()) {
            ed.putString("iruviaStatus", iruviaStatus.trim());
        }
        if (lastSender != null && !lastSender.trim().isEmpty()) {
            ed.putString("lastSender", lastSender.trim());
        }
        if (lastText != null && !lastText.trim().isEmpty()) {
            ed.putString("lastText", lastText.trim());
        }
        if (lastTime != null && !lastTime.trim().isEmpty()) {
            ed.putString("lastTime", lastTime.trim());
        }
        if (todaySchedule != null) {
            ed.putString("todaySchedule", todaySchedule.trim());
        }
        ed.apply();
    }

    public static void updateAllWidgets(Context ctx) {
        try {
            AppWidgetManager mgr = AppWidgetManager.getInstance(ctx);
            ComponentName cn = new ComponentName(ctx, OfficeWidgetProvider.class);
            int[] ids = mgr.getAppWidgetIds(cn);
            if (ids != null && ids.length > 0) {
                for (int id : ids) {
                    updateAppWidget(ctx, mgr, id);
                }
            }
        } catch (Throwable ignored) {
        }
    }

    public static void updateAppWidget(Context ctx, AppWidgetManager mgr, int appWidgetId) {
        SharedPreferences sp = ctx.getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE);
        String orbia = sp.getString("orbiaStatus", "대기중");
        String iruvia = sp.getString("iruviaStatus", "대기중");
        String sender = sp.getString("lastSender", "");
        String text = sp.getString("lastText", "앱을 열면 최신 대회의실 메시지가 표시됩니다.");
        String time = sp.getString("lastTime", "대기 중");
        String sched = sp.getString("todaySchedule", "오늘 일정 확인 전");

        RemoteViews views = new RemoteViews(ctx.getPackageName(), R.layout.widget_office);
        views.setTextViewText(R.id.widget_time, time);
        views.setTextViewText(R.id.widget_orbia, "🟣 오르비아 · " + orbia);
        views.setTextViewText(R.id.widget_iruvia, "🔵 이루비아 · " + iruvia);

        String msgLine = sender.isEmpty() ? ("💬 " + text) : ("💬 " + sender + ": " + text);
        views.setTextViewText(R.id.widget_msg, msgLine);
        views.setTextViewText(R.id.widget_sched, "📅 " + (sched.isEmpty() ? "오늘 예정된 일정 없음" : sched));

        Intent open = new Intent(ctx, MainActivity.class);
        open.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent pi = PendingIntent.getActivity(
                ctx,
                0,
                open,
                PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE
        );
        views.setOnClickPendingIntent(R.id.widget_root, pi);

        mgr.updateAppWidget(appWidgetId, views);
    }

    @Override
    public void onUpdate(Context context, AppWidgetManager appWidgetManager, int[] appWidgetIds) {
        for (int appWidgetId : appWidgetIds) {
            updateAppWidget(context, appWidgetManager, appWidgetId);
        }
    }
}
