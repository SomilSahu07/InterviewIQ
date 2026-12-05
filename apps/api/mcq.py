"""Answer choices for the curated bank, with stable ordering for resumed sessions."""

import random

from bank import curated

# Each pair represents common mistakes for the corresponding technical bank question.
_TECHNICAL = """Append creates a new list visible only to the caller.|Python copies the list when the second name is assigned.
Read the entire file before splitting it into batches.|Store each parsed record in a growing list before aggregating.
The interpreter allocates a fresh default at each call.|Only class methods share default arguments between calls.
Use async to run all CPU calculations simultaneously on one core.|Call a blocking HTTP client directly from every coroutine.
The identity operator compares all characters in both strings.|Use hash codes alone to establish string equality.
The map relocates the entry whenever a key field changes.|Only the current size of the map affects lookup.
Use it only if close cannot throw an exception.|Use it only for objects managed by the garbage collector.
Volatile makes a read-modify-write operation indivisible.|Each volatile increment waits for all other threads to finish.
The pointer keeps the local array alive until it is freed.|The compiler moves the array to the heap before returning.
A vector stores all elements at permanent addresses.|Only iterators to erased elements can ever be invalidated.
Use a const reference to give the callee ownership of a temporary.|Use it when the callee must retain a private copy indefinitely.
A base destructor is selected using the allocation size.|A virtual destructor prevents construction of derived classes.
Make the balance public and check it only when displayed.|Allow each caller to update fields independently.
Make checkout inspect every payment type before calling its private methods.|Return success before the payment method reports its outcome.
Subclass whenever a dependency might change at runtime.|Put notification delivery in global state shared by all senders.
Stronger subtype preconditions are always safe for callers.|Changing accepted inputs only affects the subtype's private code.
Compare each ID only with the previous one in the input.|Add all IDs to a running sum and test whether it repeats.
The midpoint always divides lower values from higher ones even if unsorted.|Sorting matters only when the sequence contains duplicates.
A repeated node value proves the list contains a cycle.|Use two pointers that always advance at the same speed from adjacent nodes.
Use BFS whenever all edge weights are nonnegative.|Use BFS whenever the graph contains no cycles, irrespective of weights.
Use an inner join and count every matched row.|Left join and count all output rows with COUNT(*).
Index only the score column and assume every department query improves.|Use the index with the most columns regardless of the execution plan.
Read the seat count and issue a separate unconditional write.|Let both clients reserve and refresh the displayed count afterward.
A transaction always reads a single immutable snapshot at every isolation level.|A commit by another client always changes the current transaction's snapshot.
Save the source code and reload the executable.|Copy every page of the process into a new address space.
Each worker always acquires a dedicated physical core.|Thread count affects memory use but cannot affect throughput.
Terminate the process immediately for every absent page.|Skip the instruction and continue without mapping the page.
Acquire the second lock immediately while keeping the first in any order.|Increase thread priority so competing locks cannot form cycles.
DNS encrypts the browser's HTTP request.|DNS establishes the TLS session and verifies the certificate.
The IP layer guarantees arrival in sending order.|A checksum by itself reconstructs missing segments.
Retry every timed-out write because a timeout proves it failed.|Assign a different idempotency key to every retry of the same purchase.
Retry immediately across all clients to empty the queue faster.|Increase the retry count whenever the downstream latency rises.
Browser validation prevents requests from other HTTP clients.|Trust values after checking the form's JavaScript version.
Increase the page size while keeping offset pagination and no stable order.|Sort only by a timestamp shared by many rows and resume from that timestamp alone.
Move focus to the page behind the modal while it is open.|Trap every key including Escape and discard the opener's focus.
Let the most recent network response overwrite both edits.|Cache both writes under the same ETag without checking a precondition.
Fit the scaler on all data to make test statistics more accurate.|Fit a separate scaler to the test set before each evaluation.
Report only overall accuracy on a larger sample.|Raise the decision threshold to improve recall without testing.
Shuffle all months so training sees recent and future observations.|Fit lag features with future sales before splitting by date.
Retrain immediately using predictions as ground truth.|Compare only the overall number of incoming requests.
Stack additional linear layers until they introduce curvature.|Changing the width makes linear composition intrinsically nonlinear.
Keep training until validation loss matches training loss.|Tune on the final test set after each epoch.
Clipping reconstructs gradients lost through vanishing derivatives.|Clipping increases small gradients until all updates have equal length.
Apply softmax first and leave probability on padded tokens.|Treat padding tokens as ordinary words throughout pooling.
Remove all punctuation before identifying skill names.|Assume every abbreviation has one meaning across all roles.
Require an exact match on the first noun.|Compare only the number of tokens in each answer.
Assign the largest weights to words appearing in every document.|Use document length alone as a proxy for rarity.
Evaluate only whether the generated response reads fluently.|Count retrieved documents without judging their relevance.
Use the arithmetic mean because extreme values cannot affect it.|Use the maximum to summarize a typical income.
Interpret the correlation as the causal effect of one more practice hour.|Eliminate selection bias by simply increasing the sample size.
95 percent of observations must lie between the endpoints.|Exactly 95 percent of future sample means fall in this particular interval.
Independent tests preserve the original false-positive rate for the whole family.|Select the smallest p-value and report it as a prespecified test."""
_SOFT = """List every technology in the job description without describing previous work.|Describe the company's reputation and omit your own evidence.
Choose an impressive goal and measure progress only by time spent.|Wait until you feel confident before seeking feedback.
Rank the offers solely by title without comparing the work.|Choose the largest team without considering what you would learn.
Take credit for the recovery and omit who else contributed.|Describe only the final success and skip the setback.
Describe only the teammate's difficulty and leave out your action.|Claim the entire team's outcome without saying what you contributed.
Work on both in arrival order without revisiting priorities.|List the deadlines but omit the decision and its consequence.
Explain why your preferred idea should always win.|Describe a vote without explaining the alternatives or evidence.
Evaluate the decision only using what you knew at the time.|Name the outcome but omit what changed your assessment.
List every tool you installed without explaining the problem.|Describe only the project title and team size.
Say all feedback helps without giving a learning example.|Describe a compliment unrelated to a change in your work.
Wait until the deadline before asking for any help.|Escalate immediately without narrowing down the question.
Give a list of departments without describing any interaction.|State a general preference without an example.
Count the number of pages you read as proof of mastery.|Repeat the definition without testing it in a new situation.
Claim expertise based on familiarity with the name.|Ignore the requirement and discuss an unrelated strength.
Ask only about the title on the completion certificate.|Ask how many interns were hired without discussing the work.
Present the largest observed number as proof of improvement.|Invent a baseline from memory to complete the comparison.
List the tool's features without naming the task you performed.|Describe the tutorial length instead of an outcome you checked.
Describe the slide layout without mentioning the audience's needs.|Claim the presentation was clearer without explaining any change.
Explain your original opinion without identifying new evidence.|Describe the new opinion without saying why you changed it.
Start implementing your preferred interpretation before checking it.|Describe the ambiguity but omit how the team resolved it.
Correct the document silently and assume everyone has the new version.|Explain who else could have caught the mistake first.
Describe the author as careless and leave out specific examples.|Discuss only whether the current output is correct.
List the omitted features without explaining why scope changed.|Say the deadline was met without identifying the trade-off.
Select the metric that best supports your initial recommendation.|Average the numbers without checking what they measure."""
_PAIRS = dict(
    zip(
        (r["prompt"] for r in curated()),
        (s.split("|") for s in (_TECHNICAL + "\n" + _SOFT).splitlines()),
        strict=True,
    )
)


_BY_ID = {str(r["id"]): _PAIRS[r["prompt"]] for r in curated()}


def choices(q):
    base_id = str(q.get("id", "")).removeprefix("follow-")
    wrong = q.get("distractors") or _PAIRS.get(q["prompt"]) or _BY_ID.get(base_id)
    if not wrong:
        wrong = [
            "Assert a result without checking it against the evidence.",
            "Describe a different task and assume its outcome also applies here.",
        ]
    options = list(dict.fromkeys([q["reference"], *wrong]))
    random.Random(q["prompt"]).shuffle(options)
    return options
