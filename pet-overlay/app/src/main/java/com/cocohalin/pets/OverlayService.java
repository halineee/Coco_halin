package com.cocohalin.pets;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.content.pm.ServiceInfo;
import android.graphics.PixelFormat;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.provider.Settings;
import android.view.Gravity;
import android.view.WindowManager;

/**
 * Keeps the pet strip on screen above other apps.
 *
 * The window is FLAG_NOT_TOUCHABLE so every touch goes to the app underneath.
 * Since Android 12 the system only lets touches pass through an overlay whose
 * window alpha is at most 0.8, so the opacity is capped there.
 */
public class OverlayService extends Service {
    static final String ACTION_STOP = "com.cocohalin.pets.STOP";
    static final float MAX_ALPHA = 0.8f;
    private static final String CHANNEL = "pets";
    private static final int NOTIF_ID = 1;

    private WindowManager wm;
    private PetView view;
    private boolean screenReceiverRegistered;

    private final BroadcastReceiver screenReceiver = new BroadcastReceiver() {
        @Override public void onReceive(Context ctx, Intent intent) {
            if (view == null) return;
            // Stop animating while the screen is off to save battery.
            view.setRunning(Intent.ACTION_SCREEN_ON.equals(intent.getAction()));
        }
    };

    static void start(Context ctx) {
        ctx.startForegroundService(new Intent(ctx, OverlayService.class));
    }

    static void stop(Context ctx) {
        ctx.stopService(new Intent(ctx, OverlayService.class));
    }

    @Override public IBinder onBind(Intent intent) {
        return null;
    }

    @Override public void onCreate() {
        super.onCreate();
        wm = getSystemService(WindowManager.class);
        IntentFilter f = new IntentFilter();
        f.addAction(Intent.ACTION_SCREEN_ON);
        f.addAction(Intent.ACTION_SCREEN_OFF);
        registerReceiver(screenReceiver, f);
        screenReceiverRegistered = true;
    }

    @Override public int onStartCommand(Intent intent, int flags, int startId) {
        if (intent != null && ACTION_STOP.equals(intent.getAction())) {
            Prefs.setEnabled(this, false);
            stopSelf();
            return START_NOT_STICKY;
        }
        startInForeground();
        if (!Settings.canDrawOverlays(this)) {
            stopSelf();
            return START_NOT_STICKY;
        }
        showOrUpdate();
        return START_STICKY;
    }

    private void showOrUpdate() {
        removeView();
        float dp = getResources().getDisplayMetrics().density;
        float dogDp = Prefs.dogHeightDp(this);

        view = new PetView(this, new String[] {"dog1", "dog2"});
        view.setDogHeightDp(dogDp);

        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.MATCH_PARENT,
                Math.round((dogDp * 1.7f + 12) * dp),
                WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_TOUCHABLE
                        | WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE
                        | WindowManager.LayoutParams.FLAG_HARDWARE_ACCELERATED,
                PixelFormat.TRANSLUCENT);
        lp.gravity = (Prefs.atTop(this) ? Gravity.TOP : Gravity.BOTTOM) | Gravity.CENTER_HORIZONTAL;
        lp.y = Math.round(Prefs.offsetDp(this) * dp);
        lp.alpha = Math.min(MAX_ALPHA, Prefs.opacityPercent(this) / 100f);
        lp.setTitle("CocoPets");

        wm.addView(view, lp);
        PowerManager pm = getSystemService(PowerManager.class);
        view.setRunning(pm == null || pm.isInteractive());
    }

    private void startInForeground() {
        NotificationManager nm = getSystemService(NotificationManager.class);
        nm.createNotificationChannel(new NotificationChannel(
                CHANNEL, "강아지 표시 중", NotificationManager.IMPORTANCE_MIN));

        PendingIntent open = PendingIntent.getActivity(this, 0,
                new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        PendingIntent stop = PendingIntent.getService(this, 1,
                new Intent(this, OverlayService.class).setAction(ACTION_STOP),
                PendingIntent.FLAG_IMMUTABLE);

        Notification n = new Notification.Builder(this, CHANNEL)
                .setSmallIcon(R.drawable.ic_launcher)
                .setContentTitle("강아지들이 놀고 있어요")
                .setContentText("눌러서 설정 · 끄기 버튼으로 숨기기")
                .setContentIntent(open)
                .addAction(new Notification.Action.Builder(null, "끄기", stop).build())
                .setOngoing(true)
                .build();

        if (Build.VERSION.SDK_INT >= 34) {
            startForeground(NOTIF_ID, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
        } else {
            startForeground(NOTIF_ID, n);
        }
    }

    private void removeView() {
        if (view != null) {
            view.setRunning(false);
            try {
                wm.removeView(view);
            } catch (IllegalArgumentException ignored) {
                // already gone
            }
            view = null;
        }
    }

    @Override public void onDestroy() {
        removeView();
        if (screenReceiverRegistered) {
            unregisterReceiver(screenReceiver);
            screenReceiverRegistered = false;
        }
        super.onDestroy();
    }
}
