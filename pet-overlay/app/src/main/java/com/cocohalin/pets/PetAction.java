package com.cocohalin.pets;

/** The 12 things a dog can be doing. Durations are in seconds (min..max). */
enum PetAction {
    WALK(4, 9, 3),
    RUN(2, 4, 1),
    SIT(4, 8, 2),
    LIE(5, 10, 2),
    EAT(5, 8, 2),
    DRINK(3, 6, 1),
    PLAY_BALL(5, 9, 2),
    CARRY_BREAD(5, 9, 2),
    WAG(3, 5, 2),
    YAWN(2, 3, 1),
    SLEEP(12, 25, 2),
    SCRATCH(2, 4, 1);

    final float minSec;
    final float maxSec;
    /** Relative chance of being picked. */
    final int weight;

    PetAction(float minSec, float maxSec, int weight) {
        this.minSec = minSec;
        this.maxSec = maxSec;
        this.weight = weight;
    }

    boolean moves() {
        return this == WALK || this == RUN || this == CARRY_BREAD;
    }
}
