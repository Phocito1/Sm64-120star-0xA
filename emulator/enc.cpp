// MP4 writer (H.264 + AAC) with the encoder built into Windows. Reads one record per video frame from stdin:
//   u32 width, u32 height, u32 audio frames, u32 text bytes, u32 controller (buttons<<16 | x<<8 | y), pixels (0xAARRGGBB), audio (s16 stereo 48 kHz), text (UTF-16LE)
// The frame time is the audio clock, so picture and sound cannot drift.
//   enc.exe <out.mp4> [quality 1 to 100, default 84]
#include <windows.h>
#include <mfapi.h>
#include <mfidl.h>
#include <mfreadwrite.h>
#include <codecapi.h>
#include <objidl.h>
#include <algorithm>
using std::min;
using std::max;
#include <gdiplus.h>
#include <io.h>
#include <fcntl.h>
#include <cstdio>
#include <cstring>
#include <cmath>
#include <string>
#include <vector>

// 1920x1080: the game at 1440x1080 on the left, a 480 wide panel on the right (title, speed, what is happening, stars, time, controller).
// Text = lines: title / step / explanation / speed / speed note / stars / time / badge. A record with a 1x1 picture is a title card: line 1 = heading, other lines below it.
static const int W = 1920, PW = 1440, PH = 1080, BAR = 0, H = PH + BAR, PX = 0;

// One direction of a filtered resize (triangle filter, wide enough when shrinking).
struct Taps {
  int n = -1; std::vector<int> at; std::vector<float> w; int k = 0;
  void make(int from, int to) {
    if (n == from) return;
    n = from; float s = (float)from / to, r = max(1.0f, s); k = (int)ceilf(r) * 2 + 1; at.resize((size_t)to * k); w.resize((size_t)to * k);
    for (int i = 0; i < to; i++) {
      float c = (i + 0.5f) * s - 0.5f, sum = 0; int a = (int)floorf(c) - k / 2;
      for (int j = 0; j < k; j++) { float v = max(0.0f, 1 - fabsf(a + j - c) / r); w[i * k + j] = v; sum += v; at[i * k + j] = min(max(a + j, 0), from - 1); }
      for (int j = 0; j < k; j++) w[i * k + j] /= sum;
    }
  }
};
#define CHECK(x) do { HRESULT r_ = (x); if (FAILED(r_)) { fprintf(stderr, "line %d: %08lx\n", __LINE__, (unsigned long)r_); return 1; } } while (0)

static bool get(void* p, size_t n) { return fread(p, 1, n, stdin) == n; }

static HRESULT put(IMFSinkWriter* w, DWORD stream, const void* data, DWORD bytes, LONGLONG t, LONGLONG d) {
  IMFMediaBuffer* b; IMFSample* s; BYTE* p;
  HRESULT r = MFCreateMemoryBuffer(bytes, &b);
  if (FAILED(r)) return r;
  b->Lock(&p, nullptr, nullptr); memcpy(p, data, bytes); b->Unlock(); b->SetCurrentLength(bytes);
  MFCreateSample(&s); s->AddBuffer(b); s->SetSampleTime(t); s->SetSampleDuration(d);
  r = w->WriteSample(stream, s);
  s->Release(); b->Release();
  return r;
}

#include "controller.hpp"

int main(int argc, char** argv) {
  if (argc < 2) return 2;
  _setmode(_fileno(stdin), _O_BINARY);
  std::wstring out(argv[1], argv[1] + strlen(argv[1]));
  CHECK(CoInitializeEx(nullptr, COINIT_MULTITHREADED));
  CHECK(MFStartup(MF_VERSION));
  IMFSinkWriter* w; IMFMediaType *vo, *vi, *ao, *ai; DWORD vs, as;
  CHECK(MFCreateSinkWriterFromURL(out.c_str(), nullptr, nullptr, &w));
  MFCreateMediaType(&vo); MFCreateMediaType(&vi); MFCreateMediaType(&ao); MFCreateMediaType(&ai);
  vo->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video); vo->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_H264);
  vo->SetUINT32(MF_MT_AVG_BITRATE, 12000000); vo->SetUINT32(MF_MT_INTERLACE_MODE, MFVideoInterlace_Progressive);
  vo->SetUINT32(MF_MT_MPEG2_PROFILE, eAVEncH264VProfile_High);
  MFSetAttributeSize(vo, MF_MT_FRAME_SIZE, W, H); MFSetAttributeRatio(vo, MF_MT_FRAME_RATE, 60000, 1001); MFSetAttributeRatio(vo, MF_MT_PIXEL_ASPECT_RATIO, 1, 1);
  vi->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Video); vi->SetGUID(MF_MT_SUBTYPE, MFVideoFormat_NV12);
  vi->SetUINT32(MF_MT_INTERLACE_MODE, MFVideoInterlace_Progressive); vi->SetUINT32(MF_MT_DEFAULT_STRIDE, W);
  MFSetAttributeSize(vi, MF_MT_FRAME_SIZE, W, H); MFSetAttributeRatio(vi, MF_MT_FRAME_RATE, 60000, 1001); MFSetAttributeRatio(vi, MF_MT_PIXEL_ASPECT_RATIO, 1, 1);
  for (IMFMediaType* t : {vo, vi}) {
    t->SetUINT32(MF_MT_YUV_MATRIX, MFVideoTransferMatrix_BT709); t->SetUINT32(MF_MT_VIDEO_PRIMARIES, MFVideoPrimaries_BT709);
    t->SetUINT32(MF_MT_TRANSFER_FUNCTION, MFVideoTransFunc_709); t->SetUINT32(MF_MT_VIDEO_NOMINAL_RANGE, MFNominalRange_16_235);
  }
  CHECK(w->AddStream(vo, &vs));
  IMFAttributes* q; MFCreateAttributes(&q, 4);
  q->SetUINT32(CODECAPI_AVEncCommonRateControlMode, eAVEncCommonRateControlMode_Quality); q->SetUINT32(CODECAPI_AVEncCommonQuality, argc > 2 ? atoi(argv[2]) : 84);
  q->SetUINT32(CODECAPI_AVEncMPVGOPSize, 120);
  CHECK(w->SetInputMediaType(vs, vi, q));
  for (IMFMediaType* t : {ao, ai}) {
    t->SetGUID(MF_MT_MAJOR_TYPE, MFMediaType_Audio); t->SetUINT32(MF_MT_AUDIO_BITS_PER_SAMPLE, 16);
    t->SetUINT32(MF_MT_AUDIO_SAMPLES_PER_SECOND, 48000); t->SetUINT32(MF_MT_AUDIO_NUM_CHANNELS, 2);
  }
  ao->SetGUID(MF_MT_SUBTYPE, MFAudioFormat_AAC); ao->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND, 24000);
  ai->SetGUID(MF_MT_SUBTYPE, MFAudioFormat_PCM); ai->SetUINT32(MF_MT_AUDIO_BLOCK_ALIGNMENT, 4); ai->SetUINT32(MF_MT_AUDIO_AVG_BYTES_PER_SECOND, 192000);
  CHECK(w->AddStream(ao, &as)); CHECK(w->SetInputMediaType(as, ai, nullptr));
  CHECK(w->BeginWriting());

  BITMAPINFO bi{}; bi.bmiHeader = {sizeof(BITMAPINFOHEADER), W, -H, 1, 32, BI_RGB};
  void* bits; HDC dc = CreateCompatibleDC(nullptr);
  HBITMAP bmp = CreateDIBSection(dc, &bi, DIB_RGB_COLORS, &bits, nullptr, 0); SelectObject(dc, bmp);
  auto mk = [](int px, int weight) { return CreateFontW(-px, 0, 0, 0, weight, 0, 0, 0, DEFAULT_CHARSET, 0, 0, ANTIALIASED_QUALITY, 0, L"Segoe UI"); };
  HFONT fCard = mk(92, FW_BOLD), fSub = mk(44, FW_NORMAL), fTitle = mk(26, FW_BOLD), fStep = mk(33, FW_BOLD), fBody = mk(28, FW_NORMAL), fSmall = mk(20, FW_SEMIBOLD), fBig = mk(58, FW_BOLD), fMid = mk(46, FW_BOLD);
  SetBkMode(dc, TRANSPARENT);
  auto* fb = (UINT32*)bits;

  std::vector<UINT32> px; std::vector<INT16> snd; std::wstring text; UINT32 h[5]; LONGLONG samples = 0; long n = 0;
  auto tick = [](LONGLONG s) { return s * 10000000 / 48000; };
  Controller pad(fb, W, H, PH / 720.0f);
  Taps tx, ty; std::vector<float> mid; std::vector<BYTE> nv((size_t)W * H * 3 / 2);
  auto byte = [](float v) { return (UINT32)(v < 0 ? 0 : v > 255 ? 255 : v + 0.5f); };
  while (get(h, 20)) {
    px.resize((size_t)h[0] * h[1]); snd.resize((size_t)h[2] * 2); text.resize(h[3] / 2);
    if (!get(px.data(), px.size() * 4) || !get(snd.data(), snd.size() * 2) || !get(&text[0], h[3])) break;
    int sw = h[0], sh = h[1];
    memset(fb, 0, (size_t)W * PH * 4);
    if (sw > 1 && sh > 1) {
      tx.make(sw, PW); ty.make(sh, PH); mid.assign((size_t)sh * PW * 3, 0);
      for (int y = 0; y < sh; y++) {
        const UINT32* s = px.data() + (size_t)y * sw; float* d = mid.data() + (size_t)y * PW * 3;
        for (int x = 0; x < PW; x++, d += 3) for (int j = 0; j < tx.k; j++) {
          float f = tx.w[x * tx.k + j]; if (!f) continue; UINT32 p = s[tx.at[x * tx.k + j]];
          d[0] += f * (p & 255); d[1] += f * (p >> 8 & 255); d[2] += f * (p >> 16 & 255);
        }
      }
      std::vector<float> row((size_t)PW * 3);
      for (int y = 0; y < PH; y++) {
        std::fill(row.begin(), row.end(), 0.0f);
        for (int j = 0; j < ty.k; j++) {
          float f = ty.w[y * ty.k + j]; if (!f) continue; const float* s = mid.data() + (size_t)ty.at[y * ty.k + j] * PW * 3;
          for (int x = 0; x < PW * 3; x++) row[x] += f * s[x];
        }
        UINT32* d = fb + y * W + PX;
        for (int x = 0; x < PW; x++) d[x] = byte(row[x * 3]) | byte(row[x * 3 + 1]) << 8 | byte(row[x * 3 + 2]) << 16;
      }
    }
    std::vector<std::wstring> L(1); for (wchar_t c : text) if (c == L'\n') L.emplace_back(); else L.back() += c; L.resize(max<size_t>(L.size(), 8));
    auto say = [&](const std::wstring& s, int x, int y, int w, int hh, HFONT f, COLORREF c, UINT flags) { RECT q{x, y, x + w, y + hh}; SelectObject(dc, f); SetTextColor(dc, c); DrawTextW(dc, s.c_str(), -1, &q, flags | DT_NOPREFIX); };
    const COLORREF white = RGB(245, 245, 245), grey = RGB(165, 170, 182), gold = RGB(255, 205, 70), blue = RGB(120, 200, 255);
    if (sw <= 1) {                                                        // title card
      RECT all{0, 0, W, H}; HBRUSH b0 = CreateSolidBrush(RGB(12, 14, 20)); FillRect(dc, &all, b0); DeleteObject(b0); bool two = !L[1].empty();
      say(L[0], 100, two ? 380 : 0, W - 200, two ? 150 : H, fCard, white, DT_CENTER | DT_VCENTER | DT_SINGLELINE);
      if (two) say(L[1], 160, 570, W - 320, 200, fSub, grey, DT_CENTER | DT_WORDBREAK);
    } else {
      RECT all{PW, 0, W, H}; HBRUSH b0 = CreateSolidBrush(RGB(16, 18, 25)); FillRect(dc, &all, b0); DeleteObject(b0); const int X = PW + 28, TW = W - PW - 56;
      say(L[0], X, 26, TW, 44, fTitle, gold, DT_LEFT | DT_SINGLELINE);
      say(L[1], X, 92, TW, 84, fStep, white, DT_LEFT | DT_WORDBREAK);
      say(L[2], X, 178, TW, 300, fBody, RGB(215, 219, 228), DT_LEFT | DT_WORDBREAK);
      say(L[4].empty() ? L"SPEED" : L"SPEED  (" + L[4] + L")", X, 490, TW, 30, fSmall, grey, DT_LEFT | DT_SINGLELINE);
      say(L[3], X, 516, TW, 76, fBig, blue, DT_LEFT | DT_SINGLELINE);
      say(L"STARS IN MEMORY", X, 604, TW, 30, fSmall, grey, DT_LEFT | DT_SINGLELINE); say(L[5], X, 630, 200, 60, fMid, white, DT_LEFT | DT_SINGLELINE);
      say(L"TIME", X + 236, 604, 200, 30, fSmall, grey, DT_LEFT | DT_SINGLELINE); say(L[6], X + 236, 636, 220, 50, fStep, white, DT_LEFT | DT_SINGLELINE);
      GdiFlush(); pad.draw(h[4], W, H - 4);
      if (!L[7].empty()) { RECT q{24, 20, 330, 74}; HBRUSH b1 = CreateSolidBrush(RGB(12, 14, 20)); FillRect(dc, &q, b1); DeleteObject(b1); say(L[7], 24, 20, 306, 54, fStep, gold, DT_CENTER | DT_VCENTER | DT_SINGLELINE); }
    }
    GdiFlush();
    LONGLONG t = tick(samples), e = tick(samples + h[2]);
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {  // RGB to NV12, BT.709, 16 to 235
      UINT32 p = fb[y * W + x]; float r = p >> 16 & 255, g = p >> 8 & 255, b = p & 255;
      nv[(size_t)y * W + x] = byte(16 + 0.18259f * r + 0.61423f * g + 0.06201f * b);
      if (!(y & 1) && !(x & 1)) {
        const UINT32 z[4] = {p, fb[y * W + x + 1], fb[(y + 1) * W + x], fb[(y + 1) * W + x + 1]}; r = g = b = 0;
        for (UINT32 v : z) r += (v >> 16 & 255) * 0.25f, g += (v >> 8 & 255) * 0.25f, b += (v & 255) * 0.25f;
        BYTE* c = nv.data() + (size_t)W * H + (size_t)(y / 2) * W + x;
        c[0] = byte(128 - 0.10064f * r - 0.33857f * g + 0.43922f * b); c[1] = byte(128 + 0.43922f * r - 0.39894f * g - 0.04027f * b);
      }
    }
    CHECK(put(w, vs, nv.data(), (DWORD)nv.size(), t, e - t));
    if (h[2]) CHECK(put(w, as, snd.data(), h[2] * 4, t, e - t));
    samples += h[2]; n++;
  }
  CHECK(w->Finalize());
  printf("frames %ld seconds %.3f rate %.4f\n", n, samples / 48000.0, n * 48000.0 / samples);
  return 0;
}
