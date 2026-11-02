// dxgi_capture.c - DXGI Desktop Duplication 真截屏
// 纯 C 实现，用 Vtable 调 COM 接口
#define INITGUID
#include <d3d11.h>
#include <dxgi1_2.h>
#include <stdio.h>
#include <string.h>

static ID3D11Device *g_dev = NULL;
static ID3D11DeviceContext *g_ctx = NULL;
static IDXGIOutputDuplication *g_dup = NULL;
static int g_frame_w = 0, g_frame_h = 0;

int dxgi_capture_init(void) {
    HRESULT hr;
    D3D_FEATURE_LEVEL fl;
    hr = D3D11CreateDevice(NULL, D3D_DRIVER_TYPE_HARDWARE, NULL, 0,
        NULL, 0, D3D11_SDK_VERSION, &g_dev, &fl, &g_ctx);
    if (FAILED(hr)) { printf("[dxgi] D3D11CreateDevice fail hr=0x%lx\n", hr); return -1; }

    // 拿 IDXGIDevice
    IDXGIDevice *dxgi_dev = NULL;
    hr = g_dev->lpVtbl->QueryInterface(g_dev, &IID_IDXGIDevice, (void**)&dxgi_dev);
    if (FAILED(hr)) { printf("[dxgi] QI IDXGIDevice fail\n"); return -1; }

    // 拿 IDXGIAdapter
    IDXGIAdapter *adapter = NULL;
    hr = dxgi_dev->lpVtbl->GetAdapter(dxgi_dev, &adapter);
    if (FAILED(hr)) { printf("[dxgi] GetAdapter fail\n"); dxgi_dev->lpVtbl->Release(dxgi_dev); return -1; }

    // 枚举 output（显示器）
    IDXGIOutput *output = NULL;
    hr = adapter->lpVtbl->EnumOutputs(adapter, 0, &output);
    if (FAILED(hr)) { printf("[dxgi] EnumOutputs fail\n"); adapter->lpVtbl->Release(adapter); dxgi_dev->lpVtbl->Release(dxgi_dev); return -1; }

    // 拿 IDXGIOutput1
    IDXGIOutput1 *output1 = NULL;
    hr = output->lpVtbl->QueryInterface(output, &IID_IDXGIOutput1, (void**)&output1);
    if (FAILED(hr)) { printf("[dxgi] QI IDXGIOutput1 fail\n"); output->lpVtbl->Release(output); adapter->lpVtbl->Release(adapter); dxgi_dev->lpVtbl->Release(dxgi_dev); return -1; }

    // 关键：DuplicateOutput
    hr = output1->lpVtbl->DuplicateOutput(output1, (IUnknown*)g_dev, &g_dup);
    if (FAILED(hr)) { printf("[dxgi] DuplicateOutput fail hr=0x%lx\n", hr); output1->lpVtbl->Release(output1); output->lpVtbl->Release(output); adapter->lpVtbl->Release(adapter); dxgi_dev->lpVtbl->Release(dxgi_dev); return -1; }

    // 拿输出模式尺寸
    DXGI_OUTPUT_DESC desc;
    output->lpVtbl->GetDesc(output, &desc);
    g_frame_w = desc.DesktopCoordinates.right - desc.DesktopCoordinates.left;
    g_frame_h = desc.DesktopCoordinates.bottom - desc.DesktopCoordinates.top;

    printf("[dxgi] init ok %dx%d (duplication active)\n", g_frame_w, g_frame_h);
    output1->lpVtbl->Release(output1);
    output->lpVtbl->Release(output);
    adapter->lpVtbl->Release(adapter);
    dxgi_dev->lpVtbl->Release(dxgi_dev);
    return 0;
}

int dxgi_capture_frame(unsigned char *buf, int buf_size) {
    if (!g_dup) return -1;

    DXGI_OUTDUPL_FRAME_INFO info;
    IDXGIResource *desktop_res = NULL;
    HRESULT hr;

    // 等下一帧（100ms 超时）
    hr = g_dup->lpVtbl->AcquireNextFrame(g_dup, 100, &info, &desktop_res);
    if (FAILED(hr) || hr == DXGI_ERROR_WAIT_TIMEOUT) {
        return -1;
    }

    // 从 IDXGIResource 拿 ID3D11Texture2D
    ID3D11Texture2D *desktop_tex = NULL;
    hr = desktop_res->lpVtbl->QueryInterface(desktop_res, &IID_ID3D11Texture2D, (void**)&desktop_tex);
    if (FAILED(hr)) { g_dup->lpVtbl->ReleaseFrame(g_dup); return -1; }

    // 创建 staging texture 供 CPU 读
    D3D11_TEXTURE2D_DESC tdesc;
    desktop_tex->lpVtbl->GetDesc(desktop_tex, &tdesc);
    tdesc.Usage = D3D11_USAGE_STAGING;
    tdesc.BindFlags = 0;
    tdesc.CPUAccessFlags = D3D11_CPU_ACCESS_READ;
    tdesc.MiscFlags = 0;

    ID3D11Texture2D *staging = NULL;
    hr = g_dev->lpVtbl->CreateTexture2D(g_dev, &tdesc, NULL, &staging);
    if (FAILED(hr)) { desktop_tex->lpVtbl->Release(desktop_tex); g_dup->lpVtbl->ReleaseFrame(g_dup); return -1; }

    // Copy 到 staging
    g_ctx->lpVtbl->CopyResource(g_ctx, (ID3D11Resource*)staging, (ID3D11Resource*)desktop_tex);

    // Map 读像素
    D3D11_MAPPED_SUBRESOURCE mapped;
    hr = g_ctx->lpVtbl->Map(g_ctx, (ID3D11Resource*)staging, 0, D3D11_MAP_READ, 0, &mapped);
    if (FAILED(hr)) { staging->lpVtbl->Release(staging); desktop_tex->lpVtbl->Release(desktop_tex); g_dup->lpVtbl->ReleaseFrame(g_dup); return -1; }

    // DXGI 输出是 BGRA 顺序，每像素 4 字节
    int needed = g_frame_w * g_frame_h * 4;
    if (needed > buf_size) needed = buf_size;
    memcpy(buf, mapped.pData, needed);

    g_ctx->lpVtbl->Unmap(g_ctx, (ID3D11Resource*)staging, 0);
    staging->lpVtbl->Release(staging);
    desktop_tex->lpVtbl->Release(desktop_tex);
    g_dup->lpVtbl->ReleaseFrame(g_dup);

    printf("[dxgi] frame %dx%d BGRA %d bytes\n", g_frame_w, g_frame_h, needed);
    return needed;
}

void dxgi_capture_shutdown(void) {
    if (g_dup) g_dup->lpVtbl->Release(g_dup);
    if (g_ctx) g_ctx->lpVtbl->Release(g_ctx);
    if (g_dev) g_dev->lpVtbl->Release(g_dev);
    printf("[dxgi] shutdown\n");
}
