// The checks of tools/rune/letters, over the two C files of Rune that measure and draw text.
#include "ui_linux.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <fontconfig/fontconfig.h>

static int asked = 0, wrong = 0;
FcFontSet *__real_FcFontSort(FcConfig *, FcPattern *, FcBool, FcCharSet **, FcResult *);
FcPattern *__real_FcFontMatch(FcConfig *, FcPattern *, FcResult *);
FcFontSet *__wrap_FcFontSort(FcConfig *c, FcPattern *p, FcBool trim, FcCharSet **set, FcResult *r) { asked++; return __real_FcFontSort(c, p, trim, set, r); }
FcPattern *__wrap_FcFontMatch(FcConfig *c, FcPattern *p, FcResult *r) { asked++; return __real_FcFontMatch(c, p, r); }

static UiText *text;
typedef struct { GlyphInst glyphs[256]; uint32_t n; float width; } Line;
enum { OURS = UI_FACE_USER, THEIRS };

static void check(bool right, const char *what, const char *word) {
    if (!right) { wrong++; printf("wrong: %s: %s\n", what, word); }
}

static void face(uint32_t slot, const char *font) {
    if (!ui_text_register_face(text, slot, (const uint8_t *)font, strlen(font), 0)) { printf("no font %s\n", font); exit(2); }
}

// In a box of its measured width, where a letter that is wider than measured brings an ellipsis.
static Line draw(const char *word, uint8_t slot) {
    Line line = {0};
    ClipRect clips[2];
    uint32_t used = 0;
    uint32_t len = (uint32_t)strlen(word);
    line.width = ui_text_measure(text, 2, (const uint8_t *)word, len, 14, slot, NULL, 0);
    TextRun run = { .rect = { 0, 0, line.width, 28 }, .byte_len = len, .size_milli = 14 * 64, .face = slot, .rgba = { 255, 255, 255, 255 } };
    ui_text_begin_frame(text);
    line.n = ui_text_shape(text, &run, 1, (const uint8_t *)word, len, false, line.glyphs, 0, 256, clips, &used, 2, 0);
    return line;
}

static bool same_glyph(const GlyphInst *a, const GlyphInst *b) {
    const uint8_t *atlas = ui_text_atlas(text);
    int w = (int)(float)a->size[0], h = (int)(float)a->size[1];
    if (w != (int)(float)b->size[0] || h != (int)(float)b->size[1]) return false;
    size_t from = (size_t)lrintf((float)a->uv_pos[1] * UI_ATLAS_DIM) * UI_ATLAS_DIM + (size_t)lrintf((float)a->uv_pos[0] * UI_ATLAS_DIM);
    size_t to = (size_t)lrintf((float)b->uv_pos[1] * UI_ATLAS_DIM) * UI_ATLAS_DIM + (size_t)lrintf((float)b->uv_pos[0] * UI_ATLAS_DIM);
    for (int y = 0; y < h; y++) {
        if (memcmp(atlas + from + (size_t)y * UI_ATLAS_DIM, atlas + to + (size_t)y * UI_ATLAS_DIM, (size_t)w) != 0) return false;
    }
    return true;
}

// The two lines show the same. Only the height of the line comes from the first font, and each letter is then on a whole pixel.
static bool same(const Line *a, const Line *b) {
    float lift = a->glyphs[0].pos[1] - b->glyphs[0].pos[1];
    bool is = a->n > 0 && a->n == b->n && fabsf(a->width - b->width) < 0.01f;
    for (uint32_t i = 0; is && i < a->n; i++) {
        is = same_glyph(&a->glyphs[i], &b->glyphs[i]) && a->glyphs[i].pos[0] == b->glyphs[i].pos[0] &&
             fabsf(a->glyphs[i].pos[1] - b->glyphs[i].pos[1] - lift) <= 1;
    }
    return is;
}

// letters LATIN_FILE GONE_FILE GONE_WORD [WORD FAMILY]...: each word looks as if its own font drew all of it.
int main(int argc, char **argv) {
    text = ui_text_create(2);
    if (!text || argc < 6) return 2;
    face(OURS, argv[1]);
    draw("Report (v2) – café.pdf", OURS);
    int before = asked;
    draw("Another name, 2026.txt", OURS);
    check(asked == before, "a Latin name asks for a font", "");

    Line box = draw("\U0010FFFD", OURS);
    unlink(argv[2]);
    Line gone = draw(argv[3], OURS);
    check(gone.n > 0 && same_glyph(&gone.glyphs[0], &box.glyphs[0]), "no box without the font's file", argv[3]);
    for (int i = 4; i + 1 < argc; i += 2) {
        Line ours = draw(argv[i], OURS);
        face(THEIRS, argv[i + 1]);
        Line theirs = draw(argv[i], THEIRS);
        // Registering a face begins the atlas anew.
        ours = draw(argv[i], OURS);
        check(same(&ours, &theirs), "not as its own font draws it", argv[i]);
        char name[256];
        snprintf(name, sizeof name, "a %s.txt", argv[i]);
        Line mixed = draw(name, OURS);
        check(mixed.n == ours.n + 5, "a name is cut in a box of its own width", name);
    }
    before = asked;
    for (uint32_t c = 0x100000; c < 0x100400; c++) {
        char word[5] = { (char)0xF4, (char)(0x80 | ((c >> 12) & 63)), (char)(0x80 | ((c >> 6) & 63)), (char)(0x80 | (c & 63)), 0 };
        draw(word, OURS);
    }
    check(asked == before, "asks again for what no font has", "");
    ui_text_destroy(text);
    if (!wrong) printf("letters: %d words right\n", (argc - 4) / 2);
    return wrong != 0;
}
