# Which Blood packages fit Platelet’s compositor and rendering paths?

**Extend `abi.C` tests first. Trial `gpu.RowLayout` for rows Platelet allocates and `gpu.LeaseTracker` for one worker’s private resources.** Keep the scene, Vulkan painter, app buffer ownership, display services, per-monitor clocks and session replay in Platelet. `Gpu.Sim` can check commands. It cannot say what appeared on a monitor.

[Which Blood packages fit Platelet’s compositor and rendering paths?](https://github.com/drsh4dow/platelet/issues/135) · [Desktop planning map](https://github.com/drsh4dow/platelet/issues/117) · [Platelet main `3347e938`][workspace-1-4] · [Blood v0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25) [`427981f4`][blood-readme-20]. The latest published release at inspection matches the workspace pin. Only released APIs count here. Blood is pre-alpha; recheck these contracts on upgrade. Source inspection only: no build, simulation, app trial, GPU run or physical measurement.

## Compatibility and smallest decision tests

All candidates supply portable Blood logic on Linux with empty runtime capability lists and no added native runtime library. `shader` depends on `color`; `ui.render_plan` depends on `gpu`. See the manifests for [gpu][gpu-package], [math][math-package], [color][color-package], [shader][shader-package], [abi][abi-package], [timeline][timeline-package] and [ui.render_plan][ui-package]. Native requirements below belong to hosts or verification. [GPU][gpu-budget-tests-136-292], [math][math-math-tests-1122] and [color][color-color-tests-535-548] have zero-heap test wrappers. Latency, copying and allocation in a Platelet integration remain unmeasured.

| Current path | Candidate, fit and cost | Recommendation and smallest test that could change it |
| --- | --- | --- |
| [Signed, half-open rectangles][values-14-24], [eight-part damage][region-3-12], [history per image][changes-3-29] | `math` offers [f32 vectors][math-vec-18-24] and [closed 3D bounds][math-geom-32-40]. [`gpu.DeviceBox`][gpu-layout-148-209] is unsigned and nonempty. | **Retain** projection and damage. Consider `DeviceBox.new` after clipping. Require identical pixels at the [125% split][scale-tests-3-39], including a rotated, partly off-screen variant. |
| [Courier row pitch][courier-13-24], [app storage][texture-51-58] | [`RowLayout`][gpu-layout-68-113] checks power-of-two alignment, overflow and narrowing. [`copy_rows`][gpu-layout-115-146] validates strided slices and copies bytes. | **Reuse conditionally** for owned rows. Check widths 63/64/65 at four bytes per pixel and 256-byte alignment (256/256/512), overflow refusal and zero added copies. Keep zero-size rejection, arbitrary app stride, offset and last-byte checks. |
| [GPU work][driver-3-30], [image slots][images-3-30], [cache limits][texture-lifetime-3-10] | [`LeaseTracker`][gpu-lease-124-153] preallocates tables. [`FrameRing`][gpu-ring-67-116] rotates through one active slot and scans fences. [`LruIndex`][gpu-cache-292-339] nominates victims; removal and safe destruction belong to the caller. | **Trial** leases locally; **retain** image selection and client accounting. Complete slot B before A with A still busy, then request space. Reject a ring that stalls another output or an eviction that drops a live hold. |
| [Scene and filter limits][blur-13-40] | [`ui.render_plan`][ui-contract-4-50] checks pass dependencies and external textures. [Submission][ui-plan-213-247] searches prior distinct textures per external pass. `Present` carries a color pass ID. | **Retain** the scene. Revisit for a multipass effect if five overlapping blurs preserve the four-level limit, opacity fallback and partial repair within budget. |
| [Vulkan commands][frame-316-350] and [display submissions][submission-8-50] | [`gpu.Gpu`][gpu-service-10-68] offers typed encoders, passes, copies and fences. The [driver is external][gpu-readme-3-16]. Linux sharing and display still require native integration. | **Retain** both services. Reconsider a backend after one real dma-buf import, fenced draw, display and replacement with correct release, plus refusal of an unsupported modifier. |
| [CPU reference][reference-3-40] and [session simulation][run-10-34] | `Gpu.Sim` allocates and uses a mutex. It has useful fault and command checks, with limited trace contents. | **Reuse only in tests** for code that actually uses `Gpu`. Inject a failed submit into a two-row upload; require unchanged bytes and no leaked handles. Skip an adapter that only tests a second implementation. |
| [GLSL compute shader][scene-1-31] | `shader` offers [WGSL fragment previews and Metal source][shader-host]. Linux hosts must supply compilation and execution. The current [generator][main-5-15] uses `glslc` for Vulkan 1.3 shader regeneration. | **Retain** compute. Reconsider when one rotated, cropped texture over a blurred background can be compiled and partially redrawn with matched CPU and GPU pixels. |
| [Premultiplied ARGB and stored-channel blending][scene-16-49] | `color` offers [linear RGBA and transfer functions][color-color-107-143], [primaries conversion][color-primaries-30-44] and [straight sRGB packing as `0xRRGGBBAA`][color-color-295-315]. | **Reuse** for independent conversion tests. Keep blending unchanged. Check transparent, half-red over black and opaque channel markers against [Reference][reference-sampling-3-41]; reject double premultiplication or changed transfer. |
| [DRM layout checks][kernel-tests-3-17] | `abi.C` emits [size, alignment and field offsets][abi-c-layout-134-140]. [Existing tests][kernel-tests-77-99] need Clang and Linux headers. | **Extend** to one Vulkan struct with test-only headers. A deliberate pitch-field swap must fail. Keep shader layout verification separate. |
| [Per-output deadlines][output-24-34] | [`timeline.Timebase`][timeline-time-179-239] converts rational frame rates; [`EditClock`][timeline-edit-clock-18-55] maps source and delivery frames. Neither observes display events. | **Retain** scheduling. Use rational time only for synthetic arrivals if a 60000/1001 fixture reaches 1001 s at frame 60000 and preserves the independent late-wake test below. |

## Where the contracts differ

**Geometry.** At 125%, logical x = 766 maps to 957.5. [Platelet][scale-42-75] rounds both sides to 958 using integer 120ths and pins the final edge to the mode. [`from_pt_rect`][gpu-layout-168-209] floors the right window’s start to 957 and ceils the left window’s end to 958 with zero padding. The resulting one-pixel overlap is useful for conservative damage but changes ownership at a split. Separately, the [live uploader][texture-180-198] reads bounded damaged rows into existing storage. Adding a staging copy to use a slice helper would defeat that contract.

**Ownership.** [Core][core-46-51] limits requests to 64 per turn and budgets result streams separately. [A turn never waits][turn]. Keep [direct display eligibility][monitors-245-275], [route fallback][route-3-20], [app charges][textures-3-27] and [ordered release][releases-3-27] there. A [painter reply][painter-3-45], GPU completion, [flip and end of a displaced read][screens-13-38] are separate observations. A worker’s [exit][lifetime-3-32] cannot certify retirement.

**Worker trial.** For a private scratch allocation, give each worker incarnation a fresh epoch. Cap resources including retiring generations, outstanding submissions, distinct uses and the input list itself. [Submit][gpu-lease-471-545] scans that list and **mints its own fence**. Reserve before touching the driver; refuse excess work. Map that fence to the actual [queue counter and value][lookout-3-37]. On [definite non-submission][ending-43-68], complete the bookkeeping fence locally; hold uncertain work until proven safe. [Device retirement][gpu-lease-424-469] scans bindings and leaves outstanding holds intact. Test two submissions sharing one resource, reverse completion, retirement and rebinding, a stale completion from the prior epoch and an uncertain submit. Require exactly one reclaim per retired generation after its final use. Upstream opportunity: explicit reservation and cancellation for definitely rejected work, independent of Linux policy.

**Native boundary.** Keep the [isolated drawing process][supervisor-23-37], [lookout][lookout-13-37] and native calls outside [capability-free core][package]. The loader names [Intel and NVIDIA libraries][vulkan-83-96]; the device requests [external memory, DRM modifiers, foreign queues and fence FDs][gpu-326-349]. `Gpu` lacks these operations and the [import checks][texture-138-149]. A new native library would need to preserve these bounds and earn its deployment and driver-support cost in measured compatibility or latency.

## What a passing simulation proves

- **Commands and bytes.** [`Gpu.Sim`][gpu-sim-15-96] provides fault injection, explicit completion, device loss and recovery. [Texture copies][gpu-ops-148-164] check usage, extent and 256-byte pitch alignment for multiple rows. [Submit][gpu-ops-316-340] validates dependencies and applies copies **at submission**, even when the returned fence is pending. [`wait_fence`][gpu-sim-456-476] completes pending work itself. A deferred fence tests bookkeeping; it cannot reproduce DMA visibility or a driver hang. The allocation limit checks [individual resources][gpu-ops-57-68]; command and fence history still grow. Bound test lengths separately. The [upstream fault test][sim-faults] inspects pending fences, injected failures and device generations.
- **No pixel execution in `Gpu.Sim`.** [`Spirv`][gpu-handles-105-112] is a format tag. [Simulated compilation][gpu-sim-149-161] accepts nonempty bytes subject to faults and state, recording format and length. [Dispatch and draws][gpu-state-438-468] append trace entries. [Attachment operations and state setters][gpu-state-41-68] do not yield rasterized pixels or a complete replay log. [Indexed draws][gpu-ops-300-313] check ranges and required slot presence, skip index contents and [ignore `base_vertex`][gpu-sim-431-434]. Try a nonempty invalid shader and a clear over known bytes. Compilation success and unchanged bytes expose both limits.
- **Fragment previews.** [`shader.load_source`][shader-shader-117-138] parses the [scalar/vector WGSL subset][shader-readme-104-126] around [`shade`][shader-wgsl-623-630]. The host gets [uniform packing][shader-schema-545-569] and [fullscreen entry points][shader-library-256-280]. [`load_module`][shader-shader-83-105] can fall back to `.GpuOnly` with the body left to a host compiler; [CPU rendering][shader-shader-tests-19-28] and [MSL emission][shader-msl-73-77] then refuse. The [WGSL guard][shader-shader-40-65] and [interpreter][shader-loop] each limit all loops together to 256 iterations per pixel; the CPU also caps [steps at 65,536][shader-interp-33-49]. [Straight-alpha RGBA8 output][shader-interp-789-818] alone can reach 1 GiB at 16384². Restrict any preview to small, trusted fixtures off the drawing path. This interpreter cannot run Platelet’s [texture fetches, shared tiles and barriers][scene-84-160].
- **Scene and session.** Keep [Reference pixel checks][reference-sim-tests-3-43] and the [off-screen GPU comparison][main-5-38] with its [one-step RGB tolerance][play-25-46]. [Seeded replay][replay-50-66] checks build identity and ordered observations; [seed 96][replay-tests-29-87] exercises repeatability and reordered-event detection. Keep [fresh simulator issuer IDs][gpu-readme] out of session comparisons. [Synthetic traffic costs][traffic-26-40] cannot predict hardware latency.

## Two verification priorities

1. **Layout drift.** Mirror the [screens test dependency][c-package] in painter tests. Map [`PlaneLayout.stride`][vulkan-164-170] explicitly to [`VkSubresourceLayout.rowPitch`](https://github.com/KhronosGroup/Vulkan-Headers/blob/b379292b2ab6df5771ba9870d53cf8b2c9295daf/include/vulkan/vulkan_core.h#L3432-L3438), including array and depth pitches. For [`Top` and `Entry`][picture-3-24], compare offsets and array strides to the compiled SPIR-V for the [GLSL `std430` block][scene-4-31]. The released [ABI dialects][abi-bridge-derive-21-24] lack that target. A reusable upstream addition would be a field-name mapping for foreign header assertions.
2. **Deadline independence.** [Each clock][clock-35-95] learns render, import, presentation and wake allowances. `Drawn` can precede GPU completion. [Earliest wake][monitors-34-43] and [retaining the target across a path change][output-416-434] matter when a neighbor stalls. Require the [100/50 Hz missed-wake mutation][deadline-tests-12-80] to be caught and the [400-arrival replay][replay-tests-12-54] to retain fewer misses and lower median/p95/p99 than the fixed 2 ms lead, with zero extra frames or idle wakes. A [late wake][late-wake] must draw once against the original target. Then compare baseline and candidate on mixed physical monitors during direct display, composition and disconnect. Record per-output misses, p95/p99, copies, allocations, retained bytes and idle wakes; reject blocking or new hot-path allocations and copies under the [project standards][coding-standards-13-30]. Hardware results remain open.

[workspace-1-4]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/workspace.blood#L1-L4
[blood-readme-20]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/README.md#L20
[gpu-package]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/package.blood
[math-package]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/math/package.blood
[color-package]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/color/package.blood
[shader-package]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/package.blood
[abi-package]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/abi/package.blood
[timeline-package]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/timeline/package.blood
[ui-package]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/ui/render_plan/package.blood
[gpu-budget-tests-136-292]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/budget_tests.blood#L136-L292
[math-math-tests-1122]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/math/math_tests.blood#L1122
[color-color-tests-535-548]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/color/color_tests.blood#L535-L548
[values-14-24]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/services/values.blood#L14-L24
[region-3-12]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/services/region.blood#L3-L12
[changes-3-29]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/changes.blood#L3-L29
[math-vec-18-24]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/math/vec.blood#L18-L24
[math-geom-32-40]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/math/geom.blood#L32-L40
[gpu-layout-148-209]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/layout.blood#L148-L209
[scale-tests-3-39]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/scale_tests.blood#L3-L39
[courier-13-24]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/courier.blood#L13-L24
[texture-51-58]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/texture.blood#L51-L58
[gpu-layout-68-113]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/layout.blood#L68-L113
[gpu-layout-115-146]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/layout.blood#L115-L146
[driver-3-30]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/driver.blood#L3-L30
[images-3-30]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/images.blood#L3-L30
[texture-lifetime-3-10]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/texture_lifetime.blood#L3-L10
[gpu-lease-124-153]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/lease.blood#L124-L153
[gpu-ring-67-116]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/ring.blood#L67-L116
[gpu-cache-292-339]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/cache.blood#L292-L339
[blur-13-40]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/services/blur.blood#L13-L40
[ui-contract-4-50]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/ui/render_plan/contract.blood#L4-L50
[ui-plan-213-247]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/ui/render_plan/plan.blood#L213-L247
[frame-316-350]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/frame.blood#L316-L350
[submission-8-50]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/screens/submission.blood#L8-L50
[gpu-service-10-68]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/service.blood#L10-L68
[gpu-readme-3-16]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/README.md#L3-L16
[reference-3-40]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/reference.blood#L3-L40
[run-10-34]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/platelet/simulate/run.blood#L10-L34
[scene-1-31]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/shaders/scene.comp#L1-L31
[main-5-15]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/tools/shaders/main.blood#L5-L15
[scene-16-49]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/services/scene.blood#L16-L49
[color-color-107-143]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/color/color.blood#L107-L143
[color-primaries-30-44]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/color/primaries.blood#L30-L44
[color-color-295-315]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/color/color.blood#L295-L315
[reference-sampling-3-41]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/reference_sampling.blood#L3-L41
[kernel-tests-3-17]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/screens/kernel_tests.blood#L3-L17
[abi-c-layout-134-140]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/abi/c_layout.blood#L134-L140
[kernel-tests-77-99]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/screens/kernel_tests.blood#L77-L99
[output-24-34]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/output.blood#L24-L34
[timeline-time-179-239]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/timeline/time.blood#L179-L239
[timeline-edit-clock-18-55]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/timeline/edit_clock.blood#L18-L55
[scale-42-75]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/scale.blood#L42-L75
[gpu-layout-168-209]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/layout.blood#L168-L209
[texture-180-198]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/texture.blood#L180-L198
[core-46-51]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/core.blood#L46-L51
[monitors-245-275]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/monitors.blood#L245-L275
[route-3-20]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/route.blood#L3-L20
[textures-3-27]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/textures.blood#L3-L27
[releases-3-27]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/buffers/releases.blood#L3-L27
[painter-3-45]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/services/painter.blood#L3-L45
[screens-13-38]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/services/screens.blood#L13-L38
[lifetime-3-32]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/lifetime.blood#L3-L32
[gpu-lease-471-545]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/lease.blood#L471-L545
[lookout-3-37]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/lookout.blood#L3-L37
[ending-43-68]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/ending.blood#L43-L68
[gpu-lease-424-469]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/lease.blood#L424-L469
[supervisor-23-37]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/supervisor.blood#L23-L37
[lookout-13-37]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/lookout.blood#L13-L37
[package]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/package.blood
[vulkan-83-96]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/vulkan.blood#L83-L96
[gpu-326-349]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/gpu.blood#L326-L349
[texture-138-149]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/texture.blood#L138-L149
[gpu-sim-15-96]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/sim.blood#L15-L96
[gpu-ops-148-164]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/ops.blood#L148-L164
[gpu-ops-316-340]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/ops.blood#L316-L340
[gpu-sim-456-476]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/sim.blood#L456-L476
[gpu-ops-57-68]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/ops.blood#L57-L68
[gpu-handles-105-112]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/handles.blood#L105-L112
[gpu-sim-149-161]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/sim.blood#L149-L161
[gpu-state-438-468]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/state.blood#L438-L468
[gpu-state-41-68]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/state.blood#L41-L68
[gpu-ops-300-313]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/ops.blood#L300-L313
[gpu-sim-431-434]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim/sim.blood#L431-L434
[shader-shader-117-138]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/shader.blood#L117-L138
[shader-readme-104-126]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/README.md#L104-L126
[shader-wgsl-623-630]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/wgsl.blood#L623-L630
[shader-schema-545-569]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/schema.blood#L545-L569
[shader-library-256-280]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/library.blood#L256-L280
[shader-shader-83-105]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/shader.blood#L83-L105
[shader-shader-tests-19-28]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/shader_tests.blood#L19-L28
[shader-msl-73-77]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/msl.blood#L73-L77
[shader-shader-40-65]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/shader.blood#L40-L65
[shader-interp-33-49]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/interp.blood#L33-L49
[shader-interp-789-818]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/interp.blood#L789-L818
[scene-84-160]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/shaders/scene.comp#L84-L160
[reference-sim-tests-3-43]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/reference_sim_tests.blood#L3-L43
[main-5-38]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/tools/scenes/main.blood#L5-L38
[play-25-46]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/tools/scenes/play.blood#L25-L46
[replay-50-66]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/platelet/simulate/replay.blood#L50-L66
[replay-tests-29-87]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/platelet/simulate/replay_tests.blood#L29-L87
[traffic-26-40]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/platelet/simulate/traffic.blood#L26-L40
[c-package]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/screens/package.blood
[vulkan-164-170]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/vulkan.blood#L164-L170
[picture-3-24]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/picture.blood#L3-L24
[scene-4-31]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/painter/shaders/scene.comp#L4-L31
[abi-bridge-derive-21-24]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/abi/bridge_derive.blood#L21-L24
[clock-35-95]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/clock.blood#L35-L95
[monitors-34-43]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/monitors.blood#L34-L43
[output-416-434]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/output.blood#L416-L434
[deadline-tests-12-80]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/deadline_tests.blood#L12-L80
[replay-tests-12-54]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/frame/replay_tests.blood#L12-L54
[coding-standards-13-30]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/CODING_STANDARDS.md#L13-L30
[shader-host]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/README.md#L3-L12
[shader-loop]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/shader/interp.blood#L723-L733
[sim-faults]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/sim_tests.blood#L115-L159
[gpu-readme]: https://github.com/anomalyco/blood/blob/427981f4d5a53da52eaa1f70b75170bd23c2de46/pkg/gpu/README.md#L8-L13
[turn]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/core.blood#L92-L97
[late-wake]: https://github.com/drsh4dow/platelet/blob/3347e938e0570b7d6dd6e844d1fc44f3405ae699/src/compositor/core/sim/session_tests.blood#L1499-L1525
