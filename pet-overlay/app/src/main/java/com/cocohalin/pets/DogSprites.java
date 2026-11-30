package com.cocohalin.pets;

import android.content.res.AssetManager;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;

import java.io.IOException;
import java.io.InputStream;
import java.util.HashMap;
import java.util.Map;

/**
 * Sprites for one dog, loaded from assets/dogs/<name>/.
 *
 * base.png             required, single pose facing RIGHT.
 * <action>_<n>.png     optional, horizontal strip of n equal-width frames for that
 *                      action (e.g. walk_4.png, sleep_2.png). When present it is
 *                      played instead of the transform-based fallback animation.
 */
final class DogSprites {
    final Bitmap base;
    private final Map<PetAction, Bitmap[]> strips = new HashMap<>();

    DogSprites(AssetManager assets, String name) throws IOException {
        String dir = "dogs/" + name;
        base = load(assets, dir + "/base.png");
        String[] files = assets.list(dir);
        if (files == null) return;
        for (String f : files) {
            if (!f.endsWith(".png") || f.equals("base.png")) continue;
            String stem = f.substring(0, f.length() - 4);
            int us = stem.lastIndexOf('_');
            if (us <= 0) continue;
            PetAction action;
            int n;
            try {
                action = PetAction.valueOf(stem.substring(0, us).toUpperCase(java.util.Locale.ROOT));
                n = Integer.parseInt(stem.substring(us + 1));
            } catch (IllegalArgumentException e) {
                continue;
            }
            if (n <= 0) continue;
            Bitmap sheet = load(assets, dir + "/" + f);
            int fw = sheet.getWidth() / n;
            Bitmap[] frames = new Bitmap[n];
            for (int i = 0; i < n; i++) {
                frames[i] = Bitmap.createBitmap(sheet, i * fw, 0, fw, sheet.getHeight());
            }
            strips.put(action, frames);
        }
    }

    Bitmap[] framesFor(PetAction action) {
        return strips.get(action);
    }

    private static Bitmap load(AssetManager assets, String path) throws IOException {
        BitmapFactory.Options o = new BitmapFactory.Options();
        o.inScaled = false;
        try (InputStream in = assets.open(path)) {
            Bitmap b = BitmapFactory.decodeStream(in, null, o);
            if (b == null) throw new IOException("cannot decode " + path);
            return b;
        }
    }
}
