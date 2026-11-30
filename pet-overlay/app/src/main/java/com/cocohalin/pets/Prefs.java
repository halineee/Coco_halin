package com.cocohalin.pets;

import android.content.Context;
import android.content.SharedPreferences;

final class Prefs {
    private Prefs() {}

    private static SharedPreferences sp(Context c) {
        return c.getSharedPreferences("pets", Context.MODE_PRIVATE);
    }

    static boolean enabled(Context c) { return sp(c).getBoolean("enabled", false); }
    static void setEnabled(Context c, boolean v) { sp(c).edit().putBoolean("enabled", v).apply(); }

    static boolean atTop(Context c) { return sp(c).getBoolean("top", false); }
    static void setAtTop(Context c, boolean v) { sp(c).edit().putBoolean("top", v).apply(); }

    /** 20..80; above 80 Android 12+ would block touches to the apps underneath. */
    static int opacityPercent(Context c) { return sp(c).getInt("opacity", 75); }
    static void setOpacityPercent(Context c, int v) { sp(c).edit().putInt("opacity", v).apply(); }

    static int offsetDp(Context c) { return sp(c).getInt("offset", 0); }
    static void setOffsetDp(Context c, int v) { sp(c).edit().putInt("offset", v).apply(); }

    static int dogHeightDp(Context c) { return sp(c).getInt("size", 56); }
    static void setDogHeightDp(Context c, int v) { sp(c).edit().putInt("size", v).apply(); }
}
