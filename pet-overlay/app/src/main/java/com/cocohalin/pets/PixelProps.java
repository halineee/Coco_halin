package com.cocohalin.pets;

import android.graphics.Canvas;
import android.graphics.Paint;

/** Tiny pixel-art props drawn as grids of squares. '.' is transparent. */
final class PixelProps {
    private PixelProps() {}

    static final String[] FOOD_BOWL = {
            "..kkkk..",
            ".kKkKkk.",
            "rrrrrrrr",
            "RrrrrrrR",
            ".RRRRRR.",
    };
    static final String[] WATER_BOWL = {
            ".wwWwww.",
            "bbbbbbbb",
            "Bbbbbbbb",
            ".BBBBBB.",
    };
    static final String[] BALL = {
            ".gg.",
            "gGgg",
            "ggGg",
            ".gg.",
    };
    static final String[] BREAD = {
            "...oooo",
            "..oOoOo",
            ".oOoOo.",
            "oOoOo..",
            "oooo...",
    };
    static final String[] HEART = {
            ".h.h.",
            "hhhhh",
            "hhhhh",
            ".hhh.",
            "..h..",
    };
    static final String[] Z = {
            "zzzz",
            "..z.",
            ".z..",
            "zzzz",
    };
    static final String[] SPARK = {
            ".s.",
            "sss",
            ".s.",
    };
    static final String[] DROP = {
            ".w",
            "ww",
    };

    private static int color(char c) {
        switch (c) {
            case 'k': return 0xFF8B5A2B; // kibble
            case 'K': return 0xFFB07A44;
            case 'r': return 0xFFE0614F; // bowl
            case 'R': return 0xFFB24536;
            case 'b': return 0xFF5A8FD8; // water bowl
            case 'B': return 0xFF3E6BB0;
            case 'w': return 0xFF9FD6F5; // water
            case 'W': return 0xFFFFFFFF;
            case 'g': return 0xFFC9E04A; // tennis ball
            case 'G': return 0xFFF4F7E0;
            case 'o': return 0xFFD99A4E; // bread
            case 'O': return 0xFFF3D29A;
            case 'h': return 0xFFFF6F91; // heart
            case 'z': return 0xFF7A86B8; // Zzz
            case 's': return 0xFFFFD25A; // sparkle
            default: return 0;
        }
    }

    /** Draws the grid with its top-left corner at (x, y), one cell = px screen pixels. */
    static void draw(Canvas c, Paint p, String[] grid, float x, float y, float px) {
        for (int row = 0; row < grid.length; row++) {
            String line = grid[row];
            for (int col = 0; col < line.length(); col++) {
                int argb = color(line.charAt(col));
                if (argb == 0) continue;
                p.setColor(argb);
                float l = x + col * px;
                float t = y + row * px;
                c.drawRect(l, t, l + px, t + px, p);
            }
        }
    }

    static int width(String[] grid) {
        return grid[0].length();
    }

    static int height(String[] grid) {
        return grid.length;
    }
}
