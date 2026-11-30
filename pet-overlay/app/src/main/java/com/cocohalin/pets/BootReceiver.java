package com.cocohalin.pets;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.provider.Settings;

/** Brings the dogs back after a reboot if they were on before. */
public class BootReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context ctx, Intent intent) {
        if (!Intent.ACTION_BOOT_COMPLETED.equals(intent.getAction())) return;
        if (Prefs.enabled(ctx) && Settings.canDrawOverlays(ctx)) {
            OverlayService.start(ctx);
        }
    }
}
