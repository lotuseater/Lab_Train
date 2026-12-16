"""Quality overlay for the pack-1210 software rows. Only train on prompt + response.

Watcher source IDs encode the expected class. Keep them as metadata only.
All surviving rows retain the original prompt, question ID and data lineage.
"""

# The 147th of 754 negative watcher-format IDs in ascending SHA order.
# The matching positive stratum has 147 items. No dependence on input order.
_NEGATIVE_MAX = "304616cfc6032b864a4ca1f398be7571737a5b0ac06b78b9cf37c17c7d5de0a9"
_EXCLUDE = {
    # All 2,826 require a line number but answer "No issues found."
    "data/ft/hf-cpp-staging/filtered-v2/review-human-clean.jsonl",
    # All 1,830 controls give one verdict. Of 302 flags, 99 have no line number,
    # refer past EOF, or land on a blank line. Keep the separate FLAG tasks.
    "data/ft/code/train/review-controls.jsonl",
    "data/ft/code/train/review-targets.jsonl",
    # 37 Python prompts with C++ signatures. The radix-sort target calls
    # std::sort and unconditionally indexes the first three items.
    "data/ft/code-rft/round2-rows/rows.jsonl",
}

# Short direct answers for conceptual questions. Avoid large unrequested
# programs, expose preconditions and correct misleading premises.
_ANSWERS = {
    "bounded-resources-0": "Require positive capacity. Guard the queue with one mutex. Producers wait until there is room, then push and notify a consumer. Consumers wait until the queue has data, then pop and notify a producer. Use predicate waits to handle spurious wakeups.",
    "bounded-resources-1": "Set one deadline with `std::chrono::steady_clock`. Before each attempt, check the remaining time and bound both the operation and its backoff by that budget. Checking the clock between attempts alone cannot stop a blocked call.",
    "bounded-resources-2": "Stop accepting new items, mark the queue closed under its mutex and wake waiting threads. Let workers finish queued tasks and exit only when the queue is both closed and empty. Join the workers before destroying shared state.",
    "bounded-resources-4": "Initialize a counting semaphore with the concurrency limit. Acquire a permit before starting the operation and release it with a scope guard on every exit path, including exceptions.",
    "bounded-resources-11": "Offer a nonblocking `try_push`. Check capacity and insert under the same lock. If full, return failure without evicting an older item, then count the dropped message.",
    "bounded-resources-12": "Set a maximum number of attempts, including the first call. Retry only transient failures, with capped backoff and jitter. Stop on success, a permanent error or the deadline. For operations with side effects, ensure retries cannot duplicate the effect.",
    "bounded-resources-13": "Measure elapsed time with `std::chrono::steady_clock`. Use a single deadline for all waits so that clock corrections and repeated wakeups cannot restart the timeout.",
    "bounded-resources-14": "Request cancellation, wake blocked workers and make long operations interruptible or time-bounded. Join the threads without holding locks they need to exit.",
    "complexity-0": "Inserting one element at the front of a `std::vector` takes O(n) time. All n existing elements must shift or move to new storage.",
    "complexity-1": "A `std::list` has no index operator. Reaching the nth element from the front takes n iterator steps. A `std::vector` locates it in constant time using its offset in contiguous storage.",
    "complexity-2": "An `std::unordered_map` lookup takes O(1) on average and O(n) in the worst case, assuming constant-time hashing and equality checks.",
    "complexity-3": "`std::sort` uses O(n log n) comparisons. In C++20, `std::stable_sort` preserves the order of equivalent elements and uses O(n log n) comparisons with enough extra memory, or O(n log² n) otherwise.",
    "complexity-4": "Both `clear()` operations have linear complexity. A set releases its nodes. A vector destroys its elements and retains its capacity, so clearing trivially destructible elements can be cheaper in practice.",
    "complexity-5": "A front insertion must make room by moving every existing vector element. A deque supports constant-time insertion at either end.",
    "complexity-6": "An `std::unordered_map` can require O(n) comparisons if many keys collide. An `std::map` guarantees O(log n) comparisons for lookup.",
    "complexity-7": "`std::sort` uses O(n log n) comparisons and typically needs less temporary storage. Use `std::stable_sort` when equivalent elements must keep their original relative order.",
    "complexity-9": "Building a priority queue from a range of n elements takes O(n) comparisons using heap construction. Pushing them one at a time can take O(n log n) comparisons in total.",
    "complexity-10": "O(n). Inserting at the front of a vector moves all existing elements, even if the vector has spare capacity.",
    "complexity-11": "`std::find` scans up to n elements. On a sorted vector, `std::binary_search` uses O(log n) comparisons and returns a boolean. Use `std::lower_bound` if you need a position.",
    "complexity-12": "With an iterator to the element, erasing it takes constant time in a list. A vector must shift the elements that follow. Locating the element by index is the part that can take linear time in a list.",
    "complexity-13": "`push_back` has amortized O(1) cost. Occasional reallocations move the existing elements, but geometric capacity growth spreads that cost over many cheap appends.",
    "complexity-14": "For existing keys, an unordered map averages O(1) lookup and can degrade to O(n). An ordered map guarantees O(log n) lookup.",
    "complexity-15": "A vector shifts its contents for each front insertion. A list links a new node at its head in constant time. Repeatedly prepending n elements can therefore cost O(n²) in a vector.",
    "complexity-16": "`std::find` performs up to n equality checks. On sorted input, `std::binary_search` uses O(log n) comparisons, but may still take O(n) iterator steps without random access.",
    "complexity-17": "A single `push_back` can take O(n) when the vector reallocates. Across a sequence of appends the amortized cost is O(1) per append.",
    "complexity-18": "Inserting k items into a vector with room for them takes work proportional to k plus the number of elements after the insertion point. Reallocation can require moving all n existing elements, for O(n + k) work.",
    "complexity-19": "`std::map` provides logarithmic lookup. `std::unordered_map` offers average constant-time lookup, with linear worst-case time when keys cluster in one bucket.",
    "const-correctness-0": "Put `const` after the parameter list, as in `int size() const;`. This prevents the function from changing ordinary data members through `this`.",
    "const-correctness-1": "`int* const p` fixes the pointer, so it cannot be reassigned. `const int* p` lets you reassign the pointer but prevents writing to the integer through it.",
    "const-correctness-2": "Mark a member `mutable` when changing it preserves the object's logical value, such as a mutex used by a const query. Synchronize shared mutable data separately.",
    "const-correctness-3": "Declare and define the function with a trailing `const`, as in `bool empty() const`. It can be called on const objects and cannot directly modify non-mutable members.",
    "const-correctness-4": "With `int* const p = &x;` you may write `*p = 3;` but cannot reassign `p`. With `const int* p = &x;` you may point `p` elsewhere but cannot assign to `*p`.",
    "error-handling-0": "Use `std::error_code` when failure is expected and callers handle it locally, or when exceptions cannot cross an interface. Check the returned error before using the result.",
    "error-handling-1": "An `std::error_code` stores a numeric value and an error category. Throw `std::system_error(ec, \"open\")` to add context and propagate it as an exception. The caller can recover the code with `e.code()`.",
    "error-handling-2": "Choose an overload that accepts an error code, for example `std::error_code ec; auto size = std::filesystem::file_size(path, ec);`. If `ec` is set, handle the failure before using `size`.",
    "error-handling-3": "Exceptions crossing a library boundary require compatible exception runtimes and ABIs. If callers may use a different toolchain or a C interface, catch exceptions at the boundary and return a documented error.",
    "error-handling-4": "`std::bad_alloc` reports allocation failure without identifying the requested size, operation or resource limit. Record that context where the allocation is attempted, avoiding further allocations on the failure path.",
    "formatting-diffs-0": "Inspect the staged diff with `git diff --cached`. Use `git add -p` to stage only the intended edits, then recheck the staged changes.",
    "formatting-diffs-1": "Commit mechanical formatting separately so reviewers can isolate the behavior change and verify it independently.",
    "formatting-diffs-2": "Disable whole-file formatting on save for the project, or switch to formatting modified lines only. Check the diff before committing.",
    "formatting-diffs-3": "Enclose the smallest necessary region between `// clang-format off` and `// clang-format on`. Explain what the manual layout preserves.",
    "formatting-diffs-4": "Follow the surrounding style and format only the lines you change. Place any broader cleanup in a separate commit.",
    "helpers-nesting-0": "A named helper lets the caller show the main steps while the helper handles local decisions. Extract a coherent task with clear inputs and outputs so readers can understand the caller without opening every helper.",
    "helpers-nesting-1": "Deep nesting makes readers track several conditions at once. Use guard clauses for early exits and extract a named helper when a branch represents a separate decision.",
    "helpers-nesting-2": "The loop can show which elements it visits while a named function explains what happens to each element. This also lets you test the per-item behavior independently.",
    "helpers-nesting-3": "Guard clauses handle edge cases immediately and leave the main path at one indentation level. Helpers can give complicated conditions names that explain their purpose.",
    "helpers-nesting-4": "Let the switch dispatch to a named helper for each substantial case. Keep simple cases inline and make any intentional fallthrough explicit.",
    "hide-complexity-0": "Forward-declare an implementation type in the public header and store a pointer to it. Define the type in the source file. With `std::unique_ptr<Impl>`, define the owning class's destructor where `Impl` is complete.",
    "hide-complexity-1": "Constructors should ask for the inputs needed to build a valid object. Exposing internal bookkeeping forces callers to track invariants and makes future implementation changes harder.",
    "hide-complexity-2": "A `detail` namespace signals that names are internal, but it does not enforce privacy. Keep private declarations out of public headers and use an unnamed namespace for translation-unit-local helpers.",
    "hide-complexity-3": "Private helpers let you change internal steps without changing the calls clients make. They also keep implementation details out of the public API.",
    "hide-complexity-4": "A factory takes the caller's requirements, selects an implementation and returns a ready-to-use object. Callers need no knowledge of the construction sequence.",
    "move-semantics-0": "Unless the type specifies a stronger guarantee, a moved-from standard library object is valid but its value is unspecified. You may destroy it, assign to it or call operations whose preconditions hold.",
    "move-semantics-1": "A named lvalue cannot bind directly to a fixed `T&&` parameter. `std::move(x)` produces an xvalue that can bind to it. The receiving function decides whether to move from `x`.",
    "move-semantics-2": "No. `std::move` is a cast. In `int y = std::move(x);` the value is copied and `x` remains unchanged.",
    "move-semantics-3": "You can destroy the container, assign to it or call queries such as `empty()`. Check the result before using an operation such as `front()` that requires an element.",
    "move-semantics-4": "The cast itself is valid. Initialization from the result may use a copy constructor taking `const T&`. If a deleted move constructor is the best match, the initialization fails to compile.",
    "move-semantics-5": "The original object may have surrendered its resource. For example, after transferring a `std::unique_ptr` to another pointer, dereferencing the original would dereference a null pointer.",
    "move-semantics-6": "Check the type's contract. Standard library objects generally remain valid with unspecified values, so operations without preconditions still work. A user-defined type must document its own post-move behavior.",
    "move-semantics-7": "Moving may transfer the resource you planned to use. Check the type's documented guarantees or assign a new value before relying on its contents.",
    "move-semantics-8": "Give the object a known value before the next iteration uses it. For example, assign the next input string to a moved-from string before appending more text.",
    "move-semantics-9": "For standard library types, assume a valid but unspecified state unless documented otherwise. Destruction and operations with satisfied preconditions remain valid. User-defined types can have different contracts.",
    "move-semantics-10": "A moved-from standard library object is generally valid with an unspecified value. Some types give stronger guarantees. For example, a `std::unique_ptr` becomes empty when moved into a different pointer.",
    "move-semantics-12": "An ordinary scalar keeps its value in `int y = std::move(x);`. Reading `x` afterward is fine. `std::move` only changes the expression's value category.",
    "move-semantics-13": "Yes, a correctly implemented move leaves the source safe to destroy at the end of its lifetime. Do not manually destroy an automatic object that will be destroyed again on scope exit.",
    "move-semantics-14": "Assign fresh contents or call `clear()` before filling the container again. Do not assume that moving from it made it empty.",
    "move-semantics-15": "You can query `size()` or `empty()`, clear the vector, assign to it or append new elements. Check the current size before indexing.",
    "move-semantics-16": "Yes. After ownership passes to a different pointer the source is empty. Assign it a new `std::make_unique<T>()` result before dereferencing it.",
    "move-semantics-18": "Moving a mapped value out of a `std::map` leaves the entry and its key in place. The mapped value's state depends on its type. Moving the entire map is a different operation.",
    "move-semantics-19": "`std::move` casts its argument to an rvalue reference so overload resolution can select a move operation. The selected constructor or assignment operator performs the actual transfer.",
    "raii-0": "Open the file with a local `std::ifstream` or `std::ofstream`. Its destructor closes the file when scope ends, including during exception unwinding.",
    "raii-1": "A local `std::lock_guard` unlocks the mutex at scope exit, even after an early return or exception. This keeps acquisition and release paired.",
    "raii-2": "A local `std::unique_ptr<T>` owns the allocation and releases it on destruction. Construct it with `std::make_unique<T>()` so every exit path has the same cleanup.",
    "raii-3": "Use `std::jthread` in C++20. Its destructor requests a stop and joins a joinable thread. Ensure the worker can finish, including when an exception leaves the owning scope.",
    "rule-of-zero-0": "Let value members and RAII types manage resources. When their default copying, moving and destruction match the class's intended behavior, omit custom special member functions.",
    "rule-of-zero-2": "Delegating ownership to standard resource types reduces the number of cleanup and transfer paths you must maintain. Implement special members only when the default behavior does not fit.",
    "rule-of-zero-3": "Use members such as `std::vector` and `std::unique_ptr` to manage resources. The compiler can then generate or disable copy and move operations according to those members' semantics.",
    "rule-of-zero-4": "Copying a raw pointer copies its address, and destroying it does not delete the pointee. This can work for a non-owning observer whose lifetime is managed elsewhere. Use an owning type when the class must release the object.",
    "shared-weak-ptr-0": "Choose one direction for ownership. For example, a parent can own its children with `std::shared_ptr` while each child refers back with `std::weak_ptr`. Call `lock()` and check the result before using the parent.",
    "shared-weak-ptr-3": "A weak pointer does not increase the strong ownership count. It keeps the control block alive. A successful `lock()` creates a temporary strong owner.",
    "shared-weak-ptr-4": "Inherit publicly from `std::enable_shared_from_this<T>` when an already shared object must give callbacks a weak reference to itself. Use `weak_from_this()` after shared ownership has been established.",
    "std-algorithms-0": "Use `auto it = std::find_if(v.begin(), v.end(), pred);`. If `it != v.end()`, it points to the first matching element.",
    "std-algorithms-1": "Use `std::count_if(items.begin(), items.end(), pred)`. It returns the number of elements for which `pred` is true.",
    "std-algorithms-2": "Use `std::transform(src.begin(), src.end(), std::back_inserter(dst), transform_one);` to append one transformed result per input.",
    "std-algorithms-3": "Start with an empty destination vector and call `std::copy_if(src.begin(), src.end(), std::back_inserter(dst), keep);`.",
    "std-algorithms-4": "In C++20, `std::erase_if(v, [&](const auto& x) { return !keep(x); });` removes every element that fails the predicate.",
    "std-algorithms-5": "In C++20, use `std::erase_if(v, pred);`. In earlier versions, use `v.erase(std::remove_if(v.begin(), v.end(), pred), v.end());`.",
    "std-algorithms-6": "Use `std::transform(src.begin(), src.end(), std::back_inserter(dst), f);` for a destination that supports `push_back`. For a pre-sized destination, use `dst.begin()` instead.",
    "std-algorithms-7": "`std::any_of(items.begin(), items.end(), pred)` returns true as soon as a matching element is found.",
    "std-algorithms-8": "Use `std::copy_if(src.begin(), src.end(), std::back_inserter(dst), keep);`. Choose a predicate that returns true for elements you want to copy.",
    "std-algorithms-9": "Use `std::count(v.begin(), v.end(), value)` to count elements equal to `value`.",
    "std-algorithms-10": "With C++20 ranges, use `auto n = std::ranges::count_if(items, pred);` from `<algorithm>`.",
    "std-algorithms-11": "Compose views with `auto result = items | std::views::filter(keep) | std::views::transform(f);`. Iteration applies `f` only to matching elements, without an intermediate container.",
    "std-algorithms-12": "In C++20, call `std::erase_if(v, pred);`. It removes matching items and returns the number erased.",
    "std-algorithms-13": "Use `auto it = std::ranges::find_if(items, pred);` in C++20. Test `it != items.end()` before dereferencing it.",
    "std-algorithms-14": "`std::any_of(first, last, pred)` checks whether at least one element satisfies the predicate.",
    "std-algorithms-15": "Use `auto count = std::count_if(first, last, pred);` from `<algorithm>`.",
    "std-algorithms-16": "For an in-place transformation, use `std::transform(v.begin(), v.end(), v.begin(), f);`. Each result replaces the corresponding input.",
    "std-algorithms-17": "Use `std::any_of(v.begin(), v.end(), pred)`. An empty range returns false.",
    "std-algorithms-18": "Use `std::accumulate(first, last, initial, combine)` from `<numeric>`. Choose the initial value carefully because its type determines the accumulator type.",
    "std-algorithms-19": "`std::remove_if` moves retained elements to the front and returns the new logical end. Erase the remaining tail to shrink the container, or use `std::erase_if` on a C++20 vector.",
    "testing-0": "Choose a representative negative input and the boundary just below zero. Assert the documented result or exception for each case independently of the positive tests.",
    "testing-1": "Pass the empty string to the function and assert the expected return value or documented exception. Confirm that the test reproduces the original failure on the old version.",
    "testing-2": "Construct the object with default arguments and verify its observable state through the public interface. Check the promised defaults without tying the test to private storage.",
    "testing-3": "Test a sum exactly at the maximum, then one exceeding it. Compute the expected outcome using checked or wider arithmetic and verify the documented failure behavior. Never overflow a signed integer in the test oracle.",
    "testing-4": "Test empty, single-item and larger vectors, verify both size and contents, and run the tests with a memory sanitizer or bounds-checked iterators. Passing examples alone cannot establish memory safety.",
    "unique-ptr-0": "Use `auto destination = std::move(source);`. The destination now owns the object and the source is empty.",
    "unique-ptr-1": "Use `std::unique_ptr<std::FILE, decltype(&std::fclose)> file(std::fopen(path, \"r\"), &std::fclose);`. Check `file` before use. The deleter closes a successfully opened file when the owner is destroyed.",
}


def repair(row):
    """Apply only to original pack-1210 rows. Never modify the input object."""
    if row.get("topic") != "cpp-software":
        return row
    source = row["source"]
    if source in _EXCLUDE:
        return None
    if source == "data/ft/code-v2/train/watcher-format.jsonl":
        if row["response"] == "FLAG: no\nRULE: NONE\nFIX: N/A" and row["id"] > _NEGATIVE_MAX:
            return None
    if source == "data/ft/code-v2/train/concepts.jsonl":
        key = row["source_id"].removeprefix("con-c-")
        if key in _ANSWERS:
            return dict(row, response=_ANSWERS[key])
    return row

