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
            case RUN: return 7;
            case WALK: return 6;
            case BARK: return 4;
            case WAG:
            case SCRATCH:
            case PLAY_BALL: return 7;
            case EAT:
            case DRINK: return 4;
            case SLEEP: return 1f;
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
                float speed = (action == PetAction.RUN ? 120
                        : action == PetAction.PLAY_BALL ? 85 : 45) * dp;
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
            Bitmap[] frames = sprites.framesFor(action);
            Bitmap frame = frames != null
                    ? frames[(int) (t * fps(action)) % frames.length]
                    : sprites.base;
            // Size is set by the sitting pose (base.png); every frame uses the same scale.
            float sc = dogHeightDp * dp / sprites.base.getHeight();
            spritePaint.setFilterBitmap(Math.abs(sc - Math.round(sc)) > 0.05f);
            float w = frame.getWidth() * sc;
            float h = frame.getHeight() * sc;
            float px = Math.max(1, Math.round(dogHeightDp * dp / 26f)); // prop pixel size
            float tt = t + phase;

            float dy = 0;
            if (action == PetAction.PLAY_BALL && frames == null) {
                dy = -Math.abs((float) Math.sin(tt * 5)) * 4 * px;
            }

            c.save();
            c.translate(x, ground + dy);
            c.scale(facing, 1); // sprites face right; mirror for left
            // Origin at the feet, +x is "in front of the dog".
            src.set(0, 0, frame.getWidth(), frame.getHeight());
            dst.set(-w / 2, -h, w / 2, 0);
            c.drawBitmap(frame, src, dst, spritePaint);

            // Drawn part of this frame, in the same local coordinates.
            Rect b = sprites.boundsOf(frame);
            float top = -h + b.top * sc;           // top of the dog (negative = up)
            float left = -w / 2 + b.left * sc;
            float right = -w / 2 + b.right * sc;
            float bodyW = right - left;
            float gap = 2 * px;

            switch (action) {
                case DRINK:
                    if (((int) (tt * 3)) % 2 == 0) {
                        PixelProps.draw(c, propPaint, PixelProps.DROP,
                                right - bodyW * 0.2f, top + (0 - top) * 0.6f, px);
                    }
                    break;
                case PLAY_BALL: {
                    if (frames != null) break; // the drawn frames include the ball
                    float p = (tt % 1.6f) / 1.6f;
                    float bx = right + (float) Math.sin(p * Math.PI) * bodyW * 0.9f;
                    float by = -Math.abs((float) Math.sin(p * 2 * Math.PI)) * -top * 0.7f
                            - PixelProps.height(PixelProps.BALL) * px;
                    PixelProps.draw(c, propPaint, PixelProps.BALL, bx, by - dy, px);
                    break;
                }
                case WAG: {
                    // A heart floats up a little from just above the head, then repeats.
                    float rise = (t * 10 * dp) % (10 * dp);
                    float hh = PixelProps.height(PixelProps.HEART) * px;
                    PixelProps.draw(c, propPaint, PixelProps.HEART,
                            left + bodyW * 0.55f, top - gap - hh - rise, px);
                    break;
                }
                case SLEEP: {
                    // Small Zzz drifting up from just above the sleeping dog.
                    for (int i = 0; i < 3; i++) {
                        float k = ((tt * 0.4f) + i / 3f) % 1f;
                        float zs = Math.max(1, px * (0.5f + 0.4f * k));
                        float zh = PixelProps.height(PixelProps.Z) * zs;
                        PixelProps.draw(c, propPaint, PixelProps.Z,
                                left + bodyW * (0.3f + 0.25f * k),
                                top - zh - k * 12 * dp, zs);
                    }
                    break;
                }
                case SCRATCH: {
                    float sxp = ((int) (tt * 8)) % 2 == 0 ? right - bodyW * 0.25f : left + bodyW * 0.2f;
                    PixelProps.draw(c, propPaint, PixelProps.SPARK, sxp,
                            top - gap - PixelProps.height(PixelProps.SPARK) * px, px);
                    break;
                }
                default:
                    break;
            }
            c.restore();

            String say = null;
            if (action == PetAction.YAWN && t > duration * 0.25f) say = "하암~";
            if (action == PetAction.BARK && ((int) (t * 2)) % 2 == 1) say = "멍!";
            if (say != null) {
                // Drawn unmirrored so the text reads correctly.
                float bx = x + facing * (-w / 2 + b.right * sc - 6 * dp);
                float by = ground - h + b.top * sc - 12 * dp;
                float bw = textPaint.measureText(say) + 14 * dp, bh = 18 * dp;
                dst.set(bx - bw / 2, by - bh / 2, bx + bw / 2, by + bh / 2);
                c.drawRoundRect(dst, 8 * dp, 8 * dp, bubblePaint);
                c.drawText(say, bx, by + 4 * dp, textPaint);
            }
        }
    }
}
