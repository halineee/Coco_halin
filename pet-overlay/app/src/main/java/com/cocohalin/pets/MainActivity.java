package com.cocohalin.pets;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.SeekBar;
import android.widget.Switch;
import android.widget.TextView;

public class MainActivity extends Activity {
    private Button permissionButton;
    private Switch enableSwitch;
    private float dp;

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        dp = getResources().getDisplayMetrics().density;

        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        int pad = px(20);
        col.setPadding(pad, px(32), pad, pad);

        TextView title = new TextView(this);
        title.setText("코코 펫");
        title.setTextSize(26);
        col.addView(title);
        col.addView(note("강아지 두 마리가 다른 앱 위에서 놀아요. 강아지 위를 눌러도 아래 앱이 눌려요."));

        permissionButton = new Button(this);
        permissionButton.setText("1. '다른 앱 위에 표시' 권한 허용하기");
        permissionButton.setOnClickListener(v -> startActivity(new Intent(
                Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + getPackageName()))));
        col.addView(permissionButton);

        Button battery = new Button(this);
        battery.setText("2. 절전 예외로 설정하기 (권장)");
        battery.setOnClickListener(v -> startActivity(
                new Intent(Settings.ACTION_IGNORE_BATTERY_OPTIMIZATION_SETTINGS)));
        col.addView(battery);
        col.addView(note("목록에서 '코코 펫'을 찾아 '제한 없음'으로 바꾸면 갤럭시가 강아지를 끄지 않아요."));

        enableSwitch = new Switch(this);
        enableSwitch.setText("강아지 보이기");
        enableSwitch.setTextSize(18);
        enableSwitch.setPadding(0, px(16), 0, px(8));
        enableSwitch.setChecked(Prefs.enabled(this));
        enableSwitch.setOnCheckedChangeListener((b, on) -> {
            if (on && !Settings.canDrawOverlays(this)) {
                b.setChecked(false);
                permissionButton.performClick();
                return;
            }
            Prefs.setEnabled(this, on);
            if (on) OverlayService.start(this); else OverlayService.stop(this);
        });
        col.addView(enableSwitch);

        col.addView(label("위치"));
        RadioGroup pos = new RadioGroup(this);
        pos.setOrientation(RadioGroup.HORIZONTAL);
        RadioButton bottom = radio("화면 아래", 1);
        RadioButton top = radio("화면 위", 2);
        pos.addView(bottom);
        pos.addView(top);
        pos.check(Prefs.atTop(this) ? 2 : 1);
        pos.setOnCheckedChangeListener((g, id) -> {
            Prefs.setAtTop(this, id == 2);
            apply();
        });
        col.addView(pos);

        col.addView(slider("불투명도", "%", 20, (int) (OverlayService.MAX_ALPHA * 100),
                Prefs.opacityPercent(this), v -> Prefs.setOpacityPercent(this, v)));
        col.addView(note("80%가 최대예요. 그보다 진하면 안드로이드가 아래 앱 터치를 막아요."));
        col.addView(slider("강아지 크기", "dp", 36, 96,
                Prefs.dogHeightDp(this), v -> Prefs.setDogHeightDp(this, v)));
        col.addView(slider("가장자리에서 띄우기", "dp", 0, 240,
                Prefs.offsetDp(this), v -> Prefs.setOffsetDp(this, v)));

        ScrollView scroll = new ScrollView(this);
        scroll.addView(col);
        setContentView(scroll);

        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                        != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[] {Manifest.permission.POST_NOTIFICATIONS}, 1);
        }
    }

    @Override protected void onResume() {
        super.onResume();
        boolean granted = Settings.canDrawOverlays(this);
        permissionButton.setText(granted
                ? "1. 권한 허용됨 ✓"
                : "1. '다른 앱 위에 표시' 권한 허용하기");
        permissionButton.setEnabled(!granted);
        enableSwitch.setChecked(Prefs.enabled(this) && granted);
    }

    /** Re-creates the overlay with the latest settings if it is showing. */
    private void apply() {
        if (Prefs.enabled(this) && Settings.canDrawOverlays(this)) OverlayService.start(this);
    }

    private interface IntSetter { void set(int v); }

    private View slider(String name, String unit, int min, int max, int value, IntSetter setter) {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        TextView l = label(name + ": " + value + unit);
        box.addView(l);
        SeekBar bar = new SeekBar(this);
        bar.setMax(max - min);
        bar.setProgress(Math.max(0, Math.min(max, value) - min));
        bar.setOnSeekBarChangeListener(new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar s, int p, boolean user) {
                l.setText(name + ": " + (p + min) + unit);
            }
            @Override public void onStartTrackingTouch(SeekBar s) {}
            @Override public void onStopTrackingTouch(SeekBar s) {
                setter.set(s.getProgress() + min);
                apply();
            }
        });
        box.addView(bar);
        return box;
    }

    private RadioButton radio(String text, int id) {
        RadioButton r = new RadioButton(this);
        r.setId(id);
        r.setText(text);
        r.setLayoutParams(new RadioGroup.LayoutParams(
                0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        return r;
    }

    private TextView label(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(16);
        t.setPadding(0, px(16), 0, px(4));
        return t;
    }

    private TextView note(String text) {
        TextView t = new TextView(this);
        t.setText(text);
        t.setTextSize(13);
        t.setAlpha(0.7f);
        t.setGravity(Gravity.START);
        t.setPadding(0, px(4), 0, px(8));
        return t;
    }

    private int px(int dpValue) {
        return Math.round(dpValue * dp);
    }
}
