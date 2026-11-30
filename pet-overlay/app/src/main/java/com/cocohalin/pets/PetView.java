package com.cocohalin.pets;

import android.content.Context;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.Paint;
import android.graphics.Rect;
import android.graphics.RectF;
import android.os.SystemClock;
import android.util.Log;
import android.view.View;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/** A full-width strip where the dogs live and randomly pick one of 12 actions. */
final class PetView extends View {
    private static final String TAG = "PetView";
    private static final long FRAME_MS = 50; // 20 fps is plenty for pixel art

    private final List<Dog> dogs = new ArrayList<>();
    private final Random rnd = new Random();
    private final Paint spritePaint = new Paint();
    private final Paint propPaint = new Paint();
    private final Paint bubblePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Rect src = new Rect();
    private final RectF dst = new RectF();
    private final float dp;

    private float dogHeightDp = 56;
    private boolean running;
    private long lastMs;

    private final Runnable tick = new Runnable() {
        @Override public void run() {
            if (!running) return;
            invalidate();
            postDelayed(this, FRAME_MS);
        }
    };

    PetView(Context ctx, String[] dogNames) {
        super(ctx);
        dp = ctx.getResources().getDisplayMetrics().density;
        spritePaint.setFilterBitmap(false); // keep pixels crisp
        spritePaint.setAntiAlias(false);
        propPaint.setAntiAlias(false);
        bubblePaint.setColor(0xFFFFFFFF);
        textPaint.setColor(0xFF444444);
        textPaint.setTextSize(11 * dp);
        textPaint.setTextAlign(Paint.Align.CENTER);
        for (String name : dogNames) {
            try {
                dogs.add(new Dog(new DogSprites(ctx.getAssets(), name)));
            } catch (Exception e) {
                Log.w(TAG, "skipping dog " + name, e);
            }
        }
    }

    void setDogHeightDp(float h) {
        dogHeightDp = h;
    }

    void setRunning(boolean run) {
        if (run == running) return;
        running = run;
        removeCallbacks(tick);
        if (run) {
            lastMs = SystemClock.uptimeMillis();
            post(tick);
        }
    }

    @Override protected void onDetachedFromWindow() {
        setRunning(false);
        super.onDetachedFromWindow();
    }

    @Override protected void onSizeChanged(int w, int h, int ow, int oh) {
        for (Dog d : dogs) {
            if (d.x <= 0 || d.x >= w) d.x = w * (0.2f + 0.6f * rnd.nextFloat());
            d.targetX = d.x;
        }
    }

    @Override protected void onDraw(Canvas c) {
        long now = SystemClock.uptimeMillis();
        float dt = Math.min(0.2f, (now - lastMs) / 1000f);
        lastMs = now;
        float ground = getHeight() - 4 * dp;
        for (Dog d : dogs) {
            d.update(dt);
            d.draw(c, ground);
        }
    }

    /** Frames per second for drawn animation strips. */
    private static float fps(PetAction a) {
        switch (a) {
            case RUN: return 12;
            case WALK:
            case CARRY_BREAD: return 8;
            case WAG:
            case SCRATCH:
            case PLAY_BALL: return 7;
            case EAT:
            case DRINK: return 4;
            case SLEEP: return 1.2f;
            case YAWN: return 2;
            default: return 1.5f;
        }
    }

    private PetAction randomAction(PetAction previous) {
        int total = 0;
        for (PetAction a : PetAction.values()) if (a != previous) total += a.weight;
        int r = rnd.nextInt(total);
        for (PetAction a : PetAction.values()) {
            if (a == previous) continue;
            r -= a.weight;
            if (r < 0) return a;
        }
        return PetAction.WALK;
    }

    private float range(float min, float max) {
        return min + rnd.nextFloat() * (max - min);
    }

    private final class Dog {
        final DogSprites sprites;
        PetAction action = PetAction.SIT;
        float t;          // seconds into current action
        float duration;   // seconds the current action lasts
        float x;          // centre x in view pixels
        float targetX;
        int facing = 1;   // 1 = right, -1 = left
        final float phase = rnd.nextFloat() * 10f; // desync the two dogs

        Dog(DogSprites sprites) {
            this.sprites = sprites;
            pick();
        }

        void pick() {
            action = randomAction(action);
            t = 0;
            duration = range(action.minSec, action.maxSec);
            if (action.moves()) pickTarget();
            else if (rnd.nextInt(3) == 0) facing = -facing;
        }

        void pickTarget() {
            float margin = 40 * dp;
            float w = Math.max(getWidth(), 2 * margin + 1);
            targetX = range(margin, w - margin);
        }

        void update(float dt) {
            t += dt;
            if (t >= duration) pick();
            if (action.moves()) {
                float speed = (action == PetAction.RUN ? 120 : 45) * dp;
                float diff = targetX - x;
                if (Math.abs(diff) < 2 * dp) {
                    pickTarget();
                } else {
                    facing = diff > 0 ? 1 : -1;
                    x += Math.signum(diff) * Math.min(Math.abs(diff), speed * dt);
                }
            }
        }

        void draw(Canvas c, float ground) {
            Bitmap base = sprites.base;
            int s = Math.max(1, Math.round(dogHeightDp * dp / base.getHeight()));
            float w = base.getWidth() * s;
            float h = base.getHeight() * s;
            float tt = t + phase;

            // Fallback motion: scale / rotate / offset around the feet.
            float sx = 1, sy = 1, rot = 0, dy = 0, dx = 0;
            switch (action) {
                case WALK:
                case CARRY_BREAD:
                    dy = -Math.abs((float) Math.sin(tt * 9)) * s * 1.5f;
                    rot = (float) Math.sin(tt * 9) * 2f;
                    break;
                case RUN:
                    dy = -Math.abs((float) Math.sin(tt * 14)) * s * 4f;
                    sx = 1.05f; sy = 0.95f;
                    rot = -4;
                    break;
                case SIT:
                    sy = 0.88f; sx = 0.96f;
                    break;
                case LIE:
                    sy = 0.62f; sx = 1.12f;
                    break;
                case SLEEP: {
                    float breath = (float) Math.sin(tt * 2.2f) * 0.02f;
                    sy = 0.6f + breath; sx = 1.12f;
                    break;
                }
                case EAT:
                case DRINK: {
                    float speed = action == PetAction.EAT ? 6 : 10;
                    rot = 6 + (float) Math.max(0, Math.sin(tt * speed)) * 6;
                    sy = 0.92f;
                    break;
                }
                case PLAY_BALL:
                    dy = -Math.abs((float) Math.sin(tt * 4)) * s * 5f;
                    rot = (float) Math.sin(tt * 4) * -5;
                    break;
                case WAG:
                    rot = (float) Math.sin(tt * 22) * 3f;
                    break;
                case YAWN: {
                    float k = (float) Math.sin(Math.min(1f, t / duration) * Math.PI);
                    sy = 1 + 0.1f * k; sx = 1 - 0.04f * k;
                    rot = -6 * k;
                    break;
                }
                case SCRATCH:
                    sy = 0.88f;
                    dx = (float) Math.sin(tt * 40) * s;
                    rot = (float) Math.sin(tt * 40) * 2;
                    break;
            }

            Bitmap[] frames = sprites.framesFor(action);
            Bitmap frame = base;
            if (frames != null) {
                frame = frames[(int) (t * fps(action)) % frames.length];
                // Drawn frames carry their own motion (legs, bob, tail).
                sx = sy = 1; rot = 0; dx = 0; dy = 0;
                w = frame.getWidth() * s;
                h = frame.getHeight() * s;
            }

            c.save();
            c.translate(x + dx, ground + dy);
            c.scale(facing, 1); // sprites face right; mirror for left
            // From here on: origin at the feet, +x is "in front of the dog".

            c.save();
            c.rotate(rot);
            c.scale(sx, sy);
            src.set(0, 0, frame.getWidth(), frame.getHeight());
            dst.set(-w / 2, -h, w / 2, 0);
            c.drawBitmap(frame, src, dst, spritePaint);
            float mouthX = w * 0.40f, mouthY = -h * 0.55f * sy;
            if (action == PetAction.CARRY_BREAD && frames == null) {
                PixelProps.draw(c, propPaint, PixelProps.BREAD,
                        mouthX - 2 * s, mouthY - 2 * s, s);
            }
            c.restore();

            // Where props go in front of the dog. Drawn frames have the head on
            // the right of a wider canvas, so the bowl sits under the muzzle.
            float frontX = frames != null ? w * 0.18f : w / 2 + 1 * s;
            switch (action) {
                case EAT:
                    PixelProps.draw(c, propPaint, PixelProps.FOOD_BOWL,
                            frontX - 3 * s, -PixelProps.height(PixelProps.FOOD_BOWL) * s, s);
                    break;
                case DRINK:
                    PixelProps.draw(c, propPaint, PixelProps.WATER_BOWL,
                            frontX - 3 * s, -PixelProps.height(PixelProps.WATER_BOWL) * s, s);
                    if (((int) (tt * 3)) % 2 == 0) {
                        PixelProps.draw(c, propPaint, PixelProps.DROP, frontX, -7 * s, s);
                    }
                    break;
                case PLAY_BALL: {
                    float p = (tt % 1.6f) / 1.6f;
                    float bx = frontX + (float) Math.sin(p * Math.PI) * w * 1.1f;
                    float by = -Math.abs((float) Math.sin(p * 2 * Math.PI)) * h * 0.7f
                            - PixelProps.height(PixelProps.BALL) * s;
                    PixelProps.draw(c, propPaint, PixelProps.BALL, bx, by + dy * -1, s);
                    break;
                }
                case WAG: {
                    float rise = (t * 12 * dp) % (h * 0.8f);
                    PixelProps.draw(c, propPaint, PixelProps.HEART, w * 0.12f, -h - rise / 2 - 4 * s, s);
                    break;
                }
                case SLEEP: {
                    for (int i = 0; i < 3; i++) {
                        float k = ((tt * 0.5f) + i / 3f) % 1f;
                        float zs = Math.max(1, s * (0.6f + k));
                        float zx = w * 0.25f + k * w * 0.4f;
                        float zy = -h * 0.6f - k * h * 0.8f;
                        PixelProps.draw(c, propPaint, PixelProps.Z, zx, zy, zs);
                    }
                    break;
                }
                case SCRATCH:
                    if (((int) (tt * 8)) % 2 == 0) {
                        PixelProps.draw(c, propPaint, PixelProps.SPARK, w * 0.3f, -h * 1.05f, s);
                    } else {
                        PixelProps.draw(c, propPaint, PixelProps.SPARK, w * 0.1f, -h * 1.15f, s);
                    }
                    break;
                default:
                    break;
            }
            c.restore();

            if (action == PetAction.YAWN && t > duration * 0.25f) {
                // Bubble is drawn unmirrored so the text reads correctly.
                float bx = x + facing * w * 0.45f;
                float by = ground - h - 14 * dp;
                float bw = 40 * dp, bh = 18 * dp;
                dst.set(bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2);
                c.drawRoundRect(dst, 8 * dp, 8 * dp, bubblePaint);
                c.drawText("하암~", bx, by + 4 * dp, textPaint);
            }
        }
    }
}
