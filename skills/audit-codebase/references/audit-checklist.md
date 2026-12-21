# Audit checklist

Apply every relevant check to each owned slice and to cross-slice flows. Treat these questions as investigation targets, not a list of mandatory complaints. Report only observable behavior with a concrete consequence. Skip checks that do not apply to the detected language, runtime, domain, or expected load, and record substantial unchecked areas.

## 1. Bugs, edge cases, reliability, and safety

### Logic and invariants

- Evaluate conditional branches against representative truth-table inputs. Look for inverted predicates, unreachable branches, incorrect operator precedence, and early returns that bypass required work.
- Test boundaries conceptually: empty, zero, one, maximum, last item, inclusive versus exclusive ranges, negative values, overflow, underflow, rounding, and numeric precision.
- Trace state machines and lifecycle transitions. Look for missing states, illegal transitions, stale state after failure, repeated events, and invariants broken between mutation steps.
- Compare callers with callee contracts. Check return shapes, nullability, error modes, units, ordering, ownership, and whether every caller interprets the result consistently.
- Look for the same business rule implemented differently across paths, especially money, dates, permissions, validation, and retries.

### Input, time, and data handling

- Exercise empty, null, undefined, malformed, wrongly typed, oversized, duplicate, and partially valid inputs at every external interface.
- Check parsing and serialization for lossy conversions, ambiguous defaults, schema drift, missing required fields, and backward or forward compatibility failures.
- Check time zones, daylight-saving transitions, clock skew, monotonic versus wall-clock time, locale-sensitive comparison, Unicode normalization, encoding, and byte versus character indexing.
- Verify validation and authorization on the actual untrusted input path, not only in a caller or user interface.
- Trace injection, path traversal, unsafe deserialization, weak randomness, exposed secrets, and sensitive data in logs or errors where the stack makes these relevant.

### Failure handling and partial completion

- Follow errors through catch and result-handling paths. Look for swallowed failures, catch-all handlers, fallback values mistaken for success, lost error context, and sensitive details exposed to callers.
- Check multi-step writes for transaction boundaries, ordering, rollback, compensation, and whether a failure leaves state half-mutated.
- Check retries for idempotency, attempt limits, backoff, jitter, retryable-error classification, and duplicated side effects.
- Check timeouts, cancellation, shutdown, and caller abandonment. Ensure work does not continue without bound or report success after cancellation.
- Ensure errors propagate far enough to be handled with useful context, without turning expected domain failures into process-wide failures.

### Concurrency and resources

- Inspect check-then-act sequences, shared mutable state, lazy initialization, per-process caches, queue claims, and read-modify-write operations for races.
- Check lock scope and ordering, atomicity, deadlock potential, thread or task safety, and state that must be shared across processes but is only local.
- Trace ownership of files, sockets, connections, transactions, streams, listeners, timers, locks, subscriptions, and background tasks through success, error, and shutdown paths.
- Look for unbounded queues or tasks, missing backpressure, and cleanup that depends on unreachable code or garbage-collection timing.

### Focused test gaps

- Identify risky branches, parsers, money calculations, authorization, data writes, concurrency, and failure recovery without a test that would fail when the behavior breaks.
- Check whether tests assert observable outcomes through the module interface or merely mirror implementation details, mocks, and tautologies.
- Propose one high-value failing case rather than asking for indiscriminate coverage. A missing test is a finding only when the untested behavior has concrete risk.

## 2. Architecture and design

### Cohesion, coupling, and dependency direction

- Identify modules with unrelated reasons to change, god classes or functions, feature envy, shotgun surgery, and changes that require coordinated edits across otherwise separate modules.
- Trace imports and runtime dependencies. Look for cycles, lower-level policy depending on infrastructure details, domain code coupled to transport or storage, and callers reaching past an interface into implementation details.
- Distinguish necessary domain complexity from accidental complexity caused by indirection, duplicated state, or scattered decisions.
- Evaluate whether a proposed split improves cohesion and testability. Do not recommend splitting by line count or into helpers that only shorten a function.

### SOLID checks

- **Single responsibility:** Identify distinct stakeholders or reasons to change within one module. Use observed change coupling, not class size alone, as evidence.
- **Open/closed:** Look for repeated extension scenarios that force edits to stable logic, switch chains, or many unrelated call sites. Do not demand extensibility for variation that does not exist.
- **Liskov substitution:** Compare subtype and adapter behavior with the parent or interface contract, including exceptions, side effects, ranges, ordering, and performance expectations. Flag special-case caller checks that reveal broken substitutability.
- **Interface segregation:** Find clients forced to depend on unused methods, adapters with empty or unsupported operations, and broad contracts that leak unrelated capabilities.
- **Dependency inversion:** Check whether high-level policy constructs or depends directly on replaceable infrastructure, making domain behavior hard to test or change. Accept direct construction for stable, concrete values and simple implementation details.

### Deep modules and seams

- Compare interface complexity with the behavior and leverage provided. Flag shallow pass-through modules, wrappers, factories with one product, and abstractions whose deletion would remove no complexity.
- Look for complexity repeated across callers that could gain locality behind one small, deep interface.
- Evaluate the whole interface contract: parameters, invariants, ordering constraints, error modes, configuration, and performance, not just public method count.
- Check that modules accept varying dependencies rather than secretly constructing them when substitution is needed. Prefer returned results over hidden side effects when it makes behavior through the interface clearer and testable.
- Treat one adapter as a hypothetical seam and two justified adapters as a real one. Production and test adapters may justify a seam; a speculative second implementation does not.
- Do not recommend new interfaces, factories, dependency injection, or layers merely to satisfy a pattern.
- Allow a documented `shortcut:` comment to stand as an accepted decision unless observed expected load or requirements exceed its stated limit.
- Check whether tests exercise meaningful behavior through the same interface as callers. Avoid new public surface solely to inspect private implementation.
- For deepening recommendations, classify dependencies as in-process, locally substitutable, remote but owned, or true external. Place adapters and test stand-ins accordingly rather than exposing every internal seam.

### Contracts and configuration

- Check interface clarity, naming consistency, error contracts, invariants, lifecycle, versioning, and whether callers can use the module without knowing implementation details.
- Trace configuration from environment or files to use. Look for invalid defaults, missing validation, secret leakage, environment drift, dead options, and conflicting sources of truth.

## 3. Performance and resource efficiency

- Estimate algorithmic complexity on realistic input sizes. Look for nested scans, repeated sorting, accidental quadratic behavior, and expensive work inside loops on hot paths.
- Trace repeated I/O, N+1 queries, per-item network calls, redundant serialization, repeated parsing, and synchronous blocking on event loops or limited thread pools.
- Look for repeated allocations and copies where they materially affect a hot path. Do not report micro-optimizations without a plausible workload and consequence.
- Check full collection materialization, large string or file buffering, cache growth, queues, listener collections, and retained object graphs for unbounded memory use.
- Check pagination, streaming, batching, backpressure, pool sizing, lock contention, excessive parallelism, and work duplicated by every process.
- Evaluate caching for hit effectiveness, key correctness, invalidation, stampedes, memory bounds, and stale data correctness, not just cache presence.
- Distinguish confirmed bottlenecks supported by profiles or benchmarks from code-derived potential bottlenecks. Recommend a measurement with baseline and target when runtime evidence is absent.

## 4. Duplicated code and missing reuse

- Compare copy-pasted logic and parallel implementations for drift in validation, errors, defaults, permissions, and edge cases.
- Find duplicated type, schema, serialization, and protocol definitions that can diverge. Identify which definition is the actual source of truth.
- Find repeated test setup and fixtures only when consolidation would preserve clarity and independent test isolation.
- Apply the Rule of Three before proposing a new abstraction. Merge code that represents the same invariant, not code that merely looks similar today.
- Recommend a cohesive shared helper or deeper module only when it improves locality and gives callers leverage. Name the owning path or module.
- Search the entire repository, including tests, fixtures, configuration, build scripts, reflection, and string or dynamic references, for dead code, unused options, flags, configuration, dependencies, speculative features, and wrappers that only pass calls through. Verify static and dynamic references before claiming deletion is safe.
- Prefer the smallest fix that works: deletion, reuse, standard-library capabilities, or stronger locality over new frameworks, configuration, or indirection. Estimate removable lines or dependencies only when they were actually counted.

## 5. AI code smells

- Verify suspicious APIs against the detected runtime and dependency versions. Look for hallucinated, removed, deprecated, or mismatched APIs and imports. Do not label an API deprecated without evidence.
- Find redundant checks on guaranteed invariants, repeated validation across trusted internal layers, impossible fallback branches, and defensive code that hides a broken contract rather than fixing it.
- Find catch-all handlers, generic fallback values, broad exception suppression, and automatic retries that obscure root causes or turn failures into false success.
- Find dead or unreachable code, unused parameters, placeholder implementations, unexplained type casts, lint suppressions, and comments that restate obvious code or contradict behavior.
- Check for abrupt naming and convention changes across nearby files that make the same domain concept hard to search and understand. Report only inconsistency with a concrete maintenance or correctness cost.
- Find speculative design patterns, excessive genericity, unnecessary dependencies, boilerplate without behavior, and abstractions added before a real variation or third duplication exists.
- Inspect generated-looking tests for tautological assertions, mocks that always return the expected answer, and tests that execute no meaningful behavior.
- Do not infer authorship from style. Classify an item as an AI smell only when the observed pattern itself creates a concrete risk or waste.

## 6. Better idiomatic alternatives

- Identify standard-library, platform, or existing dependency capabilities that replace custom code while preserving behavior and error semantics.
- Identify safer language constructs for resource management, null handling, type narrowing, immutability, iteration, concurrency, and error propagation that are supported by the detected version.
- Identify simpler control flow that reduces nesting, duplicated branches, or mutable state without hiding important behavior. Avoid style-only rewrites and dogmatic bans on particular keywords.
- Prefer established ecosystem idioms where they improve clarity or safety. Account for runtime compatibility, dependency cost, learning cost, and migration scope before recommending a library.
- Provide a concrete replacement or small before-and-after sketch when useful. Explain behavior preserved, compatibility constraints, and trade-offs.
- Do not recommend a rewrite solely to follow fashion, a pattern, or personal preference. A better alternative must reduce concrete risk, complexity, resource use, or maintenance effort.

## Severity and evidence rubric

Assign severity from impact and likelihood at the stated expected load:

- **Critical:** A plausible trigger causes broad outage, severe security exposure, irreversible data loss or corruption, or equivalent existential impact.
- **High:** A common input or expected workload causes major incorrect behavior, security or data-integrity risk, serious degradation, or a core flow failure.
- **Medium:** A narrower trigger causes meaningful incorrectness or degradation, or a structural issue creates repeated, demonstrated maintenance cost.
- **Low:** A localized issue has limited impact, or an improvement removes modest waste without changing required behavior.

Use **Confirmed bug** only when observed code establishes the faulty path and trigger. Use **Confirmed bottleneck** only with direct runtime evidence. Use **Potential improvement** for code-derived risks and better designs that are not measured or currently failing. Use **Design trade-off** where current behavior is valid and the recommendation exchanges one set of costs for another.
