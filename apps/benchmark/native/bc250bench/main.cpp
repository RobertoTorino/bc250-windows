// SPDX-License-Identifier: GPL-3.0-or-later
// bc250bench: our own load for the BC-250's GPU driver, a scene at a time. Win Game Benchmark starts it and reads
// what it prints. So far: the probe and two Direct3D 12 scenes.
//
//   bc250bench --probe                          what the driver says it can do, as one line "PROBE: key=value ..."
//   bc250bench --scene fill --seconds 20        one scene, as one line "BENCH: key=value ..."
//       --iterations 2048                       how heavy each pixel is: the BC-250's GPU is 98% busy with this many
//   bc250bench --scene draws --seconds 20       many small draws: what the driver costs the processor
//       --draws 20000                           how many in a frame
//       --frames C:\path\frames.txt            every frame's time in ms, a line each, for the graph
//       --marker C:\path\running.txt            written and flushed before the scene, removed after it: a hang ends
//                                               in a bugcheck on this driver, and the file then names the scene
//
// Every scene draws off screen at 1920 x 1080 and waits for the GPU after each frame, so a frame's time is the GPU's
// own. The GPU's timestamps around the draws give the time without the driver's work on the CPU, and cpu_ms is that work:
// the time to record one frame's commands and hand them to the driver.
// Exit codes: 0 done, 1 wrong arguments, 2 a call failed, 3 the GPU did not answer in 30 s or the device was removed.

#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <d3dcompiler.h>

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <cstring>
#include <cwchar>
#include <numeric>
#include <string>
#include <vector>

static const int VERSION = 1;               // one higher when a scene changes: its older results no longer compare
static const UINT WIDTH = 1920, HEIGHT = 1080;
static const double WARM_UP = 2.0;          // s before the frames count: the clock rises and the shader is compiled
static const DWORD FRAME_WAIT = 30000;      // ms for one frame before the run gives up

template <class T> struct Com {             // releases what it holds; no WRL, so any Windows compiler builds this
    T* p = nullptr;
    Com() = default;
    Com(const Com&) = delete;
    Com& operator=(const Com&) = delete;
    ~Com() { if (p) p->Release(); }
    T** operator&() { return &p; }
    T* operator->() const { return p; }
    T* get() const { return p; }
};

[[noreturn]] static void fail(int code, const char* what, HRESULT hr = S_OK) {
    printf("ERROR: %s (0x%08lX)\n", what, static_cast<unsigned long>(hr));
    fflush(stdout);
    ExitProcess(code);
}

static void check(HRESULT hr, const char* what) { if (FAILED(hr)) fail(2, what, hr); }

// *text* in the file *path*, on the disk at once: the marker is there also when the board stops a moment later
static void mark(const std::wstring& path, const std::string& text) {
    if (path.empty()) return;
    HANDLE file = CreateFileW(path.c_str(), GENERIC_WRITE, FILE_SHARE_READ, nullptr, CREATE_ALWAYS,
                              FILE_ATTRIBUTE_NORMAL | FILE_FLAG_WRITE_THROUGH, nullptr);
    if (file == INVALID_HANDLE_VALUE) return;
    DWORD written = 0;
    WriteFile(file, text.data(), static_cast<DWORD>(text.size()), &written, nullptr);
    FlushFileBuffers(file);
    CloseHandle(file);
}

static double now() {
    static LARGE_INTEGER rate = [] { LARGE_INTEGER r; QueryPerformanceFrequency(&r); return r; }();
    LARGE_INTEGER count;
    QueryPerformanceCounter(&count);
    return static_cast<double>(count.QuadPart) / static_cast<double>(rate.QuadPart);
}

struct Gpu {
    Com<IDXGIAdapter1> adapter;
    Com<ID3D12Device> device;
    DXGI_ADAPTER_DESC1 desc{};
};

// The first GPU that is no software one. The line names it, so the window can tell it is the BC-250's (1002:13FE).
static void open(Gpu& gpu) {
    Com<IDXGIFactory4> factory;
    check(CreateDXGIFactory2(0, IID_PPV_ARGS(&factory)), "CreateDXGIFactory2");
    for (UINT number = 0; ; number++) {
        Com<IDXGIAdapter1> adapter;
        if (factory->EnumAdapters1(number, &adapter) == DXGI_ERROR_NOT_FOUND) fail(2, "no GPU with Direct3D 12");
        DXGI_ADAPTER_DESC1 desc;
        adapter->GetDesc1(&desc);
        if (desc.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) continue;
        if (SUCCEEDED(D3D12CreateDevice(adapter.get(), D3D_FEATURE_LEVEL_11_0, IID_PPV_ARGS(&gpu.device)))) {
            gpu.adapter.p = adapter.p;
            adapter.p = nullptr;
            gpu.desc = desc;
            return;
        }
    }
}

static int level(D3D_FEATURE_LEVEL value) { return ((value >> 12) & 0xF) * 10 + ((value >> 8) & 0xF); }   // 12_1 as 121

// --- The probe: what the driver says it can do. Two builds' lines are compared, and a change is a finding. ---------

static int probe() {
    Gpu gpu;
    open(gpu);
    ID3D12Device* device = gpu.device.get();

    D3D_FEATURE_LEVEL asked[] = { D3D_FEATURE_LEVEL_12_2, D3D_FEATURE_LEVEL_12_1, D3D_FEATURE_LEVEL_12_0,
                                  D3D_FEATURE_LEVEL_11_1, D3D_FEATURE_LEVEL_11_0 };
    D3D12_FEATURE_DATA_FEATURE_LEVELS levels = { static_cast<UINT>(std::size(asked)), asked, D3D_FEATURE_LEVEL_11_0 };
    check(device->CheckFeatureSupport(D3D12_FEATURE_FEATURE_LEVELS, &levels, sizeof(levels)), "feature levels");

    D3D12_FEATURE_DATA_D3D12_OPTIONS options{};
    D3D12_FEATURE_DATA_D3D12_OPTIONS5 options5{};
    D3D12_FEATURE_DATA_D3D12_OPTIONS7 options7{};
    device->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS, &options, sizeof(options));
    device->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS5, &options5, sizeof(options5));    // 0 when not known
    device->CheckFeatureSupport(D3D12_FEATURE_D3D12_OPTIONS7, &options7, sizeof(options7));

    // The highest shader model: the call fails for a model the runtime does not know, so the next lower one is asked
    int shader_model = 0;
    for (D3D_SHADER_MODEL model : { D3D_SHADER_MODEL_6_6, D3D_SHADER_MODEL_6_5, D3D_SHADER_MODEL_6_4, D3D_SHADER_MODEL_6_3,
                                    D3D_SHADER_MODEL_6_2, D3D_SHADER_MODEL_6_1, D3D_SHADER_MODEL_6_0, D3D_SHADER_MODEL_5_1 }) {
        D3D12_FEATURE_DATA_SHADER_MODEL data = { model };
        if (SUCCEEDED(device->CheckFeatureSupport(D3D12_FEATURE_SHADER_MODEL, &data, sizeof(data)))) {
            shader_model = (data.HighestShaderModel >> 4) * 10 + (data.HighestShaderModel & 0xF);  // 6.6 as 66
            break;
        }
    }

    unsigned long long budget = 0;
    Com<IDXGIAdapter3> adapter3;
    if (SUCCEEDED(gpu.adapter->QueryInterface(IID_PPV_ARGS(&adapter3)))) {
        DXGI_QUERY_VIDEO_MEMORY_INFO memory{};
        if (SUCCEEDED(adapter3->QueryVideoMemoryInfo(0, DXGI_MEMORY_SEGMENT_GROUP_LOCAL, &memory))) budget = memory.Budget >> 20;
    }

    printf("PROBE: api=d3d12 vendor=%04X device=%04X feature_level=%d shader_model=%d raytracing_tier=%d "
           "mesh_shader_tier=%d conservative_raster_tier=%d rovs=%d tiled_resources_tier=%d resource_binding_tier=%d "
           "dedicated_mb=%llu shared_mb=%llu budget_mb=%llu\n",
           gpu.desc.VendorId, gpu.desc.DeviceId, level(levels.MaxSupportedFeatureLevel), shader_model,
           static_cast<int>(options5.RaytracingTier), static_cast<int>(options7.MeshShaderTier),
           static_cast<int>(options.ConservativeRasterizationTier), options.ROVsSupported ? 1 : 0,
           static_cast<int>(options.TiledResourcesTier), static_cast<int>(options.ResourceBindingTier),
           static_cast<unsigned long long>(gpu.desc.DedicatedVideoMemory >> 20),
           static_cast<unsigned long long>(gpu.desc.SharedSystemMemory >> 20), budget);
    return 0;
}

// --- The scene "fill": one triangle over the whole picture, and a pixel shader that works *iterations* times -----

static const char FILL[] = R"(
cbuffer Scene : register(b0) { uint iterations; float time; };
float4 VS(uint id : SV_VertexID) : SV_Position {
    float2 corner = float2((id << 1) & 2, id & 2);
    return float4(corner * float2(2, -2) + float2(-1, 1), 0, 1);
}
float4 PS(float4 at : SV_Position) : SV_Target {
    float2 uv = at.xy / float2(1920, 1080);
    float3 color = 0;
    for (uint i = 0; i < iterations; i++) {
        float f = i * 0.37 + time;
        color += 0.5 + 0.5 * sin(float3(uv.x * 13 + f, uv.y * 17 - f, (uv.x + uv.y) * 7 + f));
    }
    return float4(color / max(iterations, 1u), 1);
}
)";

// --- The scene "draws": thousands of small triangles, each a draw of its own with its own numbers, as a game's objects --

static const char DRAWS[] = R"(
cbuffer Place : register(b0) { float2 at; float2 size; };
cbuffer Object : register(b1) { float4 color; };
float4 VS(uint id : SV_VertexID) : SV_Position {
    float2 corner = float2(id == 1, id == 2);
    return float4(at + corner * size, 0, 1);
}
float4 PS(float4 place : SV_Position) : SV_Target { return color; }
float4 PS2(float4 place : SV_Position) : SV_Target { return color.bgra; }
)";
static const UINT OBJECT = 256;             // bytes of one draw's own numbers: the step Direct3D 12 asks for
static const UINT SWITCH = 32;              // draws after which the other pipeline comes, as a game's next material

static void compile(const char* source, const char* entry, const char* target, ID3DBlob** code) {
    Com<ID3DBlob> errors;
    HRESULT hr = D3DCompile(source, strlen(source), "scene", nullptr, nullptr, entry, target,
                            D3DCOMPILE_OPTIMIZATION_LEVEL3, 0, code, &errors);
    if (FAILED(hr)) {
        if (errors.get()) printf("%s\n", static_cast<const char*>(errors->GetBufferPointer()));
        fail(2, "the shader does not compile", hr);
    }
}

static D3D12_HEAP_PROPERTIES heap(D3D12_HEAP_TYPE type) {
    D3D12_HEAP_PROPERTIES properties{};
    properties.Type = type;
    return properties;
}

// One of the two scenes: *draws* is 0 for fill, whose pixels work *iterations* times
static int run(double seconds, UINT iterations, UINT draws, const std::wstring& marker, const std::wstring& frames) {
    const char* const source = draws ? DRAWS : FILL;
    Gpu gpu;
    open(gpu);
    ID3D12Device* device = gpu.device.get();

    D3D12_COMMAND_QUEUE_DESC queue_desc{};
    queue_desc.Type = D3D12_COMMAND_LIST_TYPE_DIRECT;
    Com<ID3D12CommandQueue> queue;
    Com<ID3D12CommandAllocator> allocator;
    Com<ID3D12GraphicsCommandList> list;
    Com<ID3D12Fence> fence;
    check(device->CreateCommandQueue(&queue_desc, IID_PPV_ARGS(&queue)), "CreateCommandQueue");
    check(device->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT, IID_PPV_ARGS(&allocator)), "CreateCommandAllocator");
    check(device->CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, allocator.get(), nullptr, IID_PPV_ARGS(&list)),
          "CreateCommandList");
    check(list->Close(), "Close");
    check(device->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&fence)), "CreateFence");
    HANDLE done = CreateEventW(nullptr, FALSE, FALSE, nullptr);

    // The picture it draws into, never shown
    D3D12_RESOURCE_DESC picture_desc{};
    picture_desc.Dimension = D3D12_RESOURCE_DIMENSION_TEXTURE2D;
    picture_desc.Width = WIDTH;
    picture_desc.Height = HEIGHT;
    picture_desc.DepthOrArraySize = 1;
    picture_desc.MipLevels = 1;
    picture_desc.Format = DXGI_FORMAT_R8G8B8A8_UNORM;
    picture_desc.SampleDesc.Count = 1;
    picture_desc.Flags = D3D12_RESOURCE_FLAG_ALLOW_RENDER_TARGET;
    D3D12_CLEAR_VALUE clear{};
    clear.Format = picture_desc.Format;
    clear.Color[3] = 1.0f;
    D3D12_HEAP_PROPERTIES on_gpu = heap(D3D12_HEAP_TYPE_DEFAULT);
    Com<ID3D12Resource> picture;
    check(device->CreateCommittedResource(&on_gpu, D3D12_HEAP_FLAG_NONE, &picture_desc, D3D12_RESOURCE_STATE_RENDER_TARGET,
                                          &clear, IID_PPV_ARGS(&picture)), "the picture");
    D3D12_DESCRIPTOR_HEAP_DESC views_desc{};
    views_desc.Type = D3D12_DESCRIPTOR_HEAP_TYPE_RTV;
    views_desc.NumDescriptors = 1;
    Com<ID3D12DescriptorHeap> views;
    check(device->CreateDescriptorHeap(&views_desc, IID_PPV_ARGS(&views)), "CreateDescriptorHeap");
    D3D12_CPU_DESCRIPTOR_HANDLE view = views->GetCPUDescriptorHandleForHeapStart();
    device->CreateRenderTargetView(picture.get(), nullptr, view);

    // The GPU's clock before and after the draw, and the 16 bytes the two times are copied to
    D3D12_QUERY_HEAP_DESC times_desc{};
    times_desc.Type = D3D12_QUERY_HEAP_TYPE_TIMESTAMP;
    times_desc.Count = 2;
    Com<ID3D12QueryHeap> times;
    check(device->CreateQueryHeap(&times_desc, IID_PPV_ARGS(&times)), "CreateQueryHeap");
    D3D12_RESOURCE_DESC read_desc{};
    read_desc.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER;
    read_desc.Width = 2 * sizeof(UINT64);
    read_desc.Height = 1;
    read_desc.DepthOrArraySize = 1;
    read_desc.MipLevels = 1;
    read_desc.SampleDesc.Count = 1;
    read_desc.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
    D3D12_HEAP_PROPERTIES readable = heap(D3D12_HEAP_TYPE_READBACK);
    Com<ID3D12Resource> read;
    check(device->CreateCommittedResource(&readable, D3D12_HEAP_FLAG_NONE, &read_desc, D3D12_RESOURCE_STATE_COPY_DEST,
                                          nullptr, IID_PPV_ARGS(&read)), "the times' buffer");
    UINT64 ticks = 0;
    check(queue->GetTimestampFrequency(&ticks), "GetTimestampFrequency");

    // The shader's numbers. fill: iterations and time. draws: a place and a size, and the draw's own part of a buffer
    Com<ID3DBlob> vertex, pixel, pixel2, signature_code, signature_errors;
    compile(source, "VS", "vs_5_0", &vertex);
    compile(source, "PS", "ps_5_0", &pixel);
    if (draws) compile(source, "PS2", "ps_5_0", &pixel2);
    D3D12_ROOT_PARAMETER numbers[2]{};
    numbers[0].ParameterType = D3D12_ROOT_PARAMETER_TYPE_32BIT_CONSTANTS;
    numbers[0].Constants.ShaderRegister = 0;
    numbers[0].Constants.Num32BitValues = draws ? 4 : 2;
    numbers[0].ShaderVisibility = draws ? D3D12_SHADER_VISIBILITY_VERTEX : D3D12_SHADER_VISIBILITY_PIXEL;
    numbers[1].ParameterType = D3D12_ROOT_PARAMETER_TYPE_CBV;
    numbers[1].Descriptor.ShaderRegister = 1;
    numbers[1].ShaderVisibility = D3D12_SHADER_VISIBILITY_PIXEL;
    D3D12_ROOT_SIGNATURE_DESC signature_desc{};
    signature_desc.NumParameters = draws ? 2 : 1;
    signature_desc.pParameters = numbers;
    check(D3D12SerializeRootSignature(&signature_desc, D3D_ROOT_SIGNATURE_VERSION_1, &signature_code, &signature_errors),
          "D3D12SerializeRootSignature");
    Com<ID3D12RootSignature> signature;
    check(device->CreateRootSignature(0, signature_code->GetBufferPointer(), signature_code->GetBufferSize(),
                                      IID_PPV_ARGS(&signature)), "CreateRootSignature");

    D3D12_GRAPHICS_PIPELINE_STATE_DESC pipeline_desc{};
    pipeline_desc.pRootSignature = signature.get();
    pipeline_desc.VS = { vertex->GetBufferPointer(), vertex->GetBufferSize() };
    pipeline_desc.PS = { pixel->GetBufferPointer(), pixel->GetBufferSize() };
    pipeline_desc.BlendState.RenderTarget[0].RenderTargetWriteMask = D3D12_COLOR_WRITE_ENABLE_ALL;
    pipeline_desc.SampleMask = UINT_MAX;
    pipeline_desc.RasterizerState.FillMode = D3D12_FILL_MODE_SOLID;
    pipeline_desc.RasterizerState.CullMode = D3D12_CULL_MODE_NONE;
    pipeline_desc.RasterizerState.DepthClipEnable = TRUE;
    pipeline_desc.PrimitiveTopologyType = D3D12_PRIMITIVE_TOPOLOGY_TYPE_TRIANGLE;
    pipeline_desc.NumRenderTargets = 1;
    pipeline_desc.RTVFormats[0] = picture_desc.Format;
    pipeline_desc.SampleDesc.Count = 1;
    Com<ID3D12PipelineState> pipeline;
    double before = now();
    check(device->CreateGraphicsPipelineState(&pipeline_desc, IID_PPV_ARGS(&pipeline)), "CreateGraphicsPipelineState");
    double pipeline_ms = (now() - before) * 1000;

    // draws: the second pipeline, and the buffer the processor writes each draw's numbers in, every frame anew
    Com<ID3D12PipelineState> pipeline2;
    Com<ID3D12Resource> objects;
    char* object = nullptr;
    if (draws) {
        pipeline_desc.PS = { pixel2->GetBufferPointer(), pixel2->GetBufferSize() };
        before = now();
        check(device->CreateGraphicsPipelineState(&pipeline_desc, IID_PPV_ARGS(&pipeline2)), "CreateGraphicsPipelineState");
        pipeline_ms += (now() - before) * 1000;
        D3D12_RESOURCE_DESC objects_desc = read_desc;
        objects_desc.Width = static_cast<UINT64>(draws) * OBJECT;
        D3D12_HEAP_PROPERTIES writable = heap(D3D12_HEAP_TYPE_UPLOAD);
        check(device->CreateCommittedResource(&writable, D3D12_HEAP_FLAG_NONE, &objects_desc, D3D12_RESOURCE_STATE_GENERIC_READ,
                                              nullptr, IID_PPV_ARGS(&objects)), "the draws' buffer");
        D3D12_RANGE none = { 0, 0 };
        check(objects->Map(0, &none, reinterpret_cast<void**>(&object)), "Map");
    }
    // Rows and columns that fill the picture, so no draw covers another
    const UINT columns = std::max(1u, static_cast<UINT>(std::ceil(std::sqrt(draws * 16.0 / 9.0))));
    const UINT rows = std::max(1u, (draws + columns - 1) / columns);

    D3D12_VIEWPORT viewport = { 0, 0, static_cast<float>(WIDTH), static_cast<float>(HEIGHT), 0, 1 };
    D3D12_RECT scissor = { 0, 0, static_cast<LONG>(WIDTH), static_cast<LONG>(HEIGHT) };
    const float black[4] = { 0, 0, 0, 1 };

    mark(marker, draws ? "scene=draws api=d3d12\r\n" : "scene=fill api=d3d12\r\n");
    std::vector<double> frame_ms, gpu_ms, cpu_ms;
    UINT64 frame = 0;
    const double start = now();
    double last = start;
    while (last - start < WARM_UP + seconds) {
        struct { UINT iterations; float time; } scene = { iterations, static_cast<float>(last - start) };
        const double begun = now();
        check(allocator->Reset(), "allocator Reset");
        check(list->Reset(allocator.get(), pipeline.get()), "list Reset");
        list->SetGraphicsRootSignature(signature.get());
        if (!draws) list->SetGraphicsRoot32BitConstants(0, 2, &scene, 0);
        list->RSSetViewports(1, &viewport);
        list->RSSetScissorRects(1, &scissor);
        list->OMSetRenderTargets(1, &view, FALSE, nullptr);
        list->EndQuery(times.get(), D3D12_QUERY_TYPE_TIMESTAMP, 0);
        list->ClearRenderTargetView(view, black, 0, nullptr);
        list->IASetPrimitiveTopology(D3D_PRIMITIVE_TOPOLOGY_TRIANGLELIST);
        if (!draws) list->DrawInstanced(3, 1, 0, 0);
        for (UINT n = 0; n < draws; n++) {
            if (n && n % SWITCH == 0) list->SetPipelineState(n / SWITCH % 2 ? pipeline2.get() : pipeline.get());
            const float place[4] = { 2.0f * static_cast<float>(n % columns) / static_cast<float>(columns) - 1,
                                     1 - 2.0f * static_cast<float>(n / columns) / static_cast<float>(rows),
                                     1.8f / static_cast<float>(columns), -1.8f / static_cast<float>(rows) };
            const float color[4] = { static_cast<float>((n + frame) % 256) / 255, static_cast<float>(n % 97) / 96, 0.5f, 1 };
            memcpy(object + static_cast<size_t>(n) * OBJECT, color, sizeof(color));
            list->SetGraphicsRoot32BitConstants(0, 4, place, 0);
            list->SetGraphicsRootConstantBufferView(1, objects->GetGPUVirtualAddress() + static_cast<UINT64>(n) * OBJECT);
            list->DrawInstanced(3, 1, 0, 0);
        }
        list->EndQuery(times.get(), D3D12_QUERY_TYPE_TIMESTAMP, 1);
        list->ResolveQueryData(times.get(), D3D12_QUERY_TYPE_TIMESTAMP, 0, 2, read.get(), 0);
        check(list->Close(), "list Close");
        ID3D12CommandList* lists[] = { list.get() };
        queue->ExecuteCommandLists(1, lists);
        const double handed = now();
        check(queue->Signal(fence.get(), ++frame), "Signal");
        check(fence->SetEventOnCompletion(frame, done), "SetEventOnCompletion");
        if (WaitForSingleObject(done, FRAME_WAIT) != WAIT_OBJECT_0) fail(3, "the GPU did not answer in 30 s");
        if (FAILED(device->GetDeviceRemovedReason())) fail(3, "the device was removed", device->GetDeviceRemovedReason());

        const double at = now();
        if (at - start >= WARM_UP) {
            UINT64* stamps = nullptr;
            D3D12_RANGE all = { 0, 2 * sizeof(UINT64) }, none = { 0, 0 };
            if (SUCCEEDED(read->Map(0, &all, reinterpret_cast<void**>(&stamps)))) {
                gpu_ms.push_back(static_cast<double>(stamps[1] - stamps[0]) * 1000.0 / static_cast<double>(ticks));
                read->Unmap(0, &none);
            }
            frame_ms.push_back((at - last) * 1000);
            cpu_ms.push_back((handed - begun) * 1000);
        }
        last = at;
    }
    CloseHandle(done);
    if (!marker.empty()) DeleteFileW(marker.c_str());
    if (frame_ms.size() < 2) fail(2, "the scene drew no frames");

    // The average, and the slowest hundredth of the frames as a frame rate
    const double total = std::accumulate(frame_ms.begin(), frame_ms.end(), 0.0);
    const double gpu_total = std::accumulate(gpu_ms.begin(), gpu_ms.end(), 0.0);
    if (!frames.empty()) {
        std::string lines;
        char number[32];
        for (double ms : frame_ms) { snprintf(number, sizeof(number), "%.3f\n", ms); lines += number; }
        mark(frames, lines);
    }
    const double cpu_total = std::accumulate(cpu_ms.begin(), cpu_ms.end(), 0.0);
    std::sort(frame_ms.begin(), frame_ms.end());
    const double slow = frame_ms[std::min(frame_ms.size() - 1, frame_ms.size() * 99 / 100)];
    printf("BENCH: scene=%s version=%d api=d3d12 width=%u height=%u %s=%u seconds=%.1f frames=%zu avg_fps=%.2f "
           "low1_fps=%.2f frame_ms=%.3f gpu_ms=%.3f cpu_ms=%.3f pipeline_ms=%.1f\n",
           draws ? "draws" : "fill", VERSION, WIDTH, HEIGHT, draws ? "draws" : "iterations",
           draws ? draws : iterations, total / 1000, frame_ms.size(), 1000.0 * static_cast<double>(frame_ms.size()) / total,
           1000.0 / slow, total / static_cast<double>(frame_ms.size()),
           gpu_ms.empty() ? 0.0 : gpu_total / static_cast<double>(gpu_ms.size()),
           cpu_total / static_cast<double>(cpu_ms.size()), pipeline_ms);
    return 0;
}

int wmain(int count, wchar_t** arguments) {
    std::wstring scene, marker, frames;
    double seconds = 20;
    UINT iterations = 2048, draws = 20000;
    bool probing = false;
    for (int n = 1; n < count; n++) {
        const std::wstring name = arguments[n];
        const wchar_t* value = n + 1 < count ? arguments[n + 1] : nullptr;
        if (name == L"--probe") probing = true;
        else if (name == L"--scene" && value) { scene = value; n++; }
        else if (name == L"--seconds" && value) { seconds = wcstod(value, nullptr); n++; }
        else if (name == L"--iterations" && value) { iterations = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--draws" && value) { draws = static_cast<UINT>(wcstoul(value, nullptr, 10)); n++; }
        else if (name == L"--frames" && value) { frames = value; n++; }
        else if (name == L"--marker" && value) { marker = value; n++; }
        else { printf("ERROR: unknown argument\n"); return 1; }
    }
    if (probing) return probe();
    if (scene == L"fill" && seconds >= 1 && iterations >= 1) return run(seconds, iterations, 0, marker, frames);
    if (scene == L"draws" && seconds >= 1 && draws >= 1 && draws <= 1000000) return run(seconds, 0, draws, marker, frames);
    printf("ERROR: give --probe, or --scene fill or draws with --seconds of 1 or more\n");
    return 1;
}
