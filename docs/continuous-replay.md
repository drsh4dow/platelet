# Continuous compositor replay

[Issue #174](https://github.com/drsh4dow/platelet/issues/174) exercises the scheduler and replay part of [F2](https://github.com/drsh4dow/platelet/issues/166#issuecomment-8168699798). Use a new trace path for each recording. The reader checks the running executable's identity.

```sh
for order in day day-reverse; do
    "$out/platelet" record simulate 174 "$order" --trace "$out/$order" --json
    "$out/platelet" replay "$out/$order" --json
done
```

## Contract

[Rest](../src/shared/events/rest.blood) supplies a clock and a bounded wait. Each owner holds one [Alarm](../src/shared/events/alarm.blood). A generation starts at one and increases on each successful reservation. A full slot refuses a second request. Cancellation and delivery consume only the matching generation. Recompute the earliest wake on resume from the cumulative suspension offset. An elapsed deadline that expired during sleep becomes immediately runnable. The caller must supply the offset and a resume wake.

The [executable example](../src/compositor/platelet/simulate/alarm_tests.blood) runs the same receiver with Linux `os.Poll` and `SimRest`. The [proof](../src/compositor/platelet/simulate/alarm_proof_tests.blood) explores two generations, including refusals, cancellation, early and stale ticks, idle and recovery. Progress assumes fair delivery of due ticks. The negative controls lose a tick and deliver one early.

## Reading the evidence

The [day](../src/compositor/platelet/simulate/day.blood) uses one production Core session and client connection with synthetic devices and peers. Two GPUs complete work together. The order selects which completion arrives first; the seed selects damage. Client 1 receives the same key pair at 0.2 s, 14,400 s and 28,799 s awake. Each burst includes a refused paint, a frame callback and a competing connection. Its recovery deadline is six 17 ms refresh allowances. The final fresh demand and drain happen after the day.

The trace `clock` row lists awake ns, elapsed ns including suspension, work ns, idle ns, idle jump count, suspended ns and post-day recovery ns. A successful day has 28,800 seconds awake and 32,400 elapsed. Work costs are synthetic. Replay regenerates the seeded decisions and compares every ordered record, including the close. The trace keeps fingerprints of sensitive fields. The [tests](../src/compositor/platelet/simulate/day_tests.blood) also compare the full in-memory playbacks and plant lost wakes, starvation, stalled time, missing effects and reordered effects.

This fixture covers compositor scheduling. The app workloads, lock authorization, resource growth and qualification thresholds in #249–252 require separate evidence. No physical suspension, display timing, live desktop clients or reference-machine performance is established here.
