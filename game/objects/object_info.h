#ifndef _object_info_h
#define _object_info_h

#include "coco.h"
#include "dynosprite.h"
#include "meadow_data.h"

/* Object and sprite groups, numbered as the files are. */
#define BEE_GROUP_IDX 1
#define WASP_GROUP_IDX 2
#define FLOWER_GROUP_IDX 3
#define HUD_GROUP_IDX 4
#define BANNER_GROUP_IDX 5

/* Sounds, numbered to match game/sounds/XX-*.wav */
#define SOUND_SIP 1
#define SOUND_DEPOSIT 2
#define SOUND_STING 3
#define SOUND_NEWDAY 4
#define SOUND_GAMEOVER 5

/* Bee sprites, in 01-bee.json order */
#define BEE_SPRITE_RIGHT 0 /* +1 for wings down */
#define BEE_SPRITE_LEFT 2
#define BEE_SPRITE_HURT 4

/* Wasp sprites, in 02-wasp.json order */
#define WASP_SPRITE_RIGHT 0
#define WASP_SPRITE_LEFT 2

/* Flower sprites, in 03-flower.json order */
#define FLOWER_SPRITE_BUD 0
#define FLOWER_SPRITE_BLOOM 1 /* + colour, 0..NUM_BLOOM_COLOURS-1 */
#define FLOWER_SPRITE_WILT (FLOWER_SPRITE_BLOOM + NUM_BLOOM_COLOURS)

/* HUD sprites, in 04-hud.json order: three inks of ten digits, then the rest */
#define HUD_INK_SCORE 0
#define HUD_INK_HIGH 10
#define HUD_INK_DAY 20
#define HUD_SPRITE_BLANK 30
#define HUD_SPRITE_PIP_FULL 31
#define HUD_SPRITE_PIP_EMPTY 32
#define HUD_SPRITE_LIFE 33
#define HUD_SPRITE_LIFE_BLANK 34

/* Banner sprites and instances */
#define BANNER_GAME_OVER 0
#define BANNER_NEW_DAY 1
#define BANNER_PRESS_FIRE 2

/* ---- The rules ---------------------------------------------------------- */

#define START_LIVES 3
#define MAX_LIVES 5
#define MAX_LOAD 3        /* sips the bee can carry */
#define DAY_QUOTA 9       /* sips delivered to finish a day */
#define INVULN_TICKS 75   /* after a respawn */
#define STUNG_TICKS 45    /* tumbling before the respawn */
#define NEWDAY_TICKS 75   /* the banner, and the wasps' head start home */
#define OVER_HOLD_TICKS 60 /* before PRESS FIRE is offered */

/* Motion, in sixteenths of a pixel per tick */
#define BEE_ACCEL 7
#define BEE_MAX_SPEED 40
#define WASP_ACCEL 2
#define WASP_BASE_SPEED 15
#define WASP_SPEED_PER_DAY 3
#define WASP_MAX_SPEED 36

/* Touch distances, centre to centre */
#define SIP_DX 9
#define SIP_DY 9
#define HIVE_DX 9
#define HIVE_DY 9
#define STING_DX 9
#define STING_DY 6

enum GameState {
    GameStatePlaying = 1,
    GameStateStung = 2,  /* bee tumbling down; wasps going home */
    GameStateNewDay = 3, /* quota met; banner up; flowers start over */
    GameStateOver = 4
};

/** Global game data.  Lives in DynoSprite's 32-byte UserGlobals block. */
typedef struct GameGlobals {
    /* The menu zeroes the first byte every time the level is launched, which
     * is the "new game" signal; the high score survives that because it is
     * guarded by a magic number that only a cold start fails to match. */
    byte initialized;
    byte magic0;
    byte magic1;
    byte gameState;
    byte lives;
    byte score[3]; /* 6 BCD digits, most significant first */
    byte high[3];
    byte day;       /* 1.. */
    byte load;      /* sips carried, 0..MAX_LOAD */
    byte delivered; /* sips delivered today */
    byte stung;     /* raised by a wasp that touches the bee */
    byte invuln;    /* ticks of grace left after a respawn */
    byte stateTimer;
    byte tick;  /* free-running */
    byte round; /* bumped at each new game and new day: others reset on it */
    unsigned beeX;
    unsigned beeY;
    unsigned rng;
} GameGlobals;

#define GLOBALS_MAGIC0 0x4e /* 'N' */
#define GLOBALS_MAGIC1 0x52 /* 'R' */

/** What the bee needs to see of a flower. */
typedef struct FlowerObjectState {
    byte spriteIdx; /* must be first */
    byte phase;     /* FLOWER_* below */
    byte colour;    /* bloom sprite offset */
    byte index;
    byte round;
    unsigned timer;
} FlowerObjectState;

#define FLOWER_BUD 0
#define FLOWER_BLOOM 1
#define FLOWER_WILT 2

MAYBE_UNUSED
static GameGlobals *gameGlobals(void) {
    return (GameGlobals *)DynospriteGlobalsPtr;
}

/** xorshift16: good enough for flowers and wasps, and cheap on a 6809. */
MAYBE_UNUSED
static byte rnd(void) {
    GameGlobals *g = gameGlobals();
    unsigned x = g->rng;
    x ^= x << 7;
    x ^= x >> 9;
    x ^= x << 8;
    g->rng = x;
    return (byte)x;
}

/**
 * Reads a key straight out of the scanned keyboard matrix.  Key codes are the
 * KEY_* values from engine/constants.asm: low nibble the column strobed, high
 * nibble the row bit.  A pressed key pulls its row low.
 */
MAYBE_UNUSED
static byte keyDown(byte keyCode) {
    byte col = keyCode & 0x0f;
    byte mask = 1 << (keyCode >> 4);
    return (DynospriteDirectPageGlobalsPtr->Input_KeyMatrix[col] & mask) ? 0 : 1;
}

#define NR_KEY_SPACE 0x37
#define NR_KEY_BREAK 0x62

/** The fire button: joystick button 1 (Z on the keyboard), or SPACE. */
MAYBE_UNUSED
static byte firePressed(void) {
    return !(DynospriteDirectPageGlobalsPtr->Input_Buttons & Joy1Button1) ||
           keyDown(NR_KEY_SPACE);
}

/** Adds packed-BCD hundreds and units to the score. */
MAYBE_UNUSED
static void addScoreBCD(byte hundreds, byte units) {
    GameGlobals *g = gameGlobals();
    byte amount[3];
    byte carry = 0;
    signed char i;

    amount[0] = 0;
    amount[1] = hundreds;
    amount[2] = units;
    for (i = 2; i >= 0; i--) {
        byte low = (g->score[i] & 0x0f) + (amount[i] & 0x0f) + carry;
        byte high;
        carry = 0;
        if (low > 9) {
            low -= 10;
            carry = 1;
        }
        high = (g->score[i] >> 4) + (amount[i] >> 4) + carry;
        carry = 0;
        if (high > 9) {
            high -= 10;
            carry = 1;
        }
        g->score[i] = (byte)((high << 4) | low);
    }
}

/** Scores `tens` tens of points (tens < 100). */
MAYBE_UNUSED
static void scoreTens(byte tens) {
    byte hundreds = 0;
    while (tens >= 10) {
        tens -= 10;
        hundreds++;
    }
    /* hundreds < 10 here, so it is already BCD */
    addScoreBCD(hundreds, (byte)(tens << 4));
}

/** How many wasps are out on a given day. */
MAYBE_UNUSED
static byte waspsForDay(byte day) {
    return day >= NUM_WASPS ? NUM_WASPS : day;
}

#endif /* _object_info_h */
