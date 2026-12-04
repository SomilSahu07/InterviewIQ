"""Original interview questions. Each row is a retrievable knowledge chunk."""

LEVELS = ["Beginner", "Intermediate", "Advanced"]
ROLES = [
    "Python Developer",
    "Java Developer",
    "Software Engineer",
    "Web Developer",
    "Data Analyst",
    "Data Scientist",
    "AI/ML Engineer",
]
TOPICS = {
    "Python": [0, 2, 4, 5, 6],
    "Java": [1, 2],
    "C/C++": [2],
    "OOP": [0, 1, 2, 3],
    "DSA": [0, 1, 2, 3, 6],
    "DBMS and SQL": list(range(7)),
    "Operating Systems": [0, 1, 2],
    "Computer Networks": [0, 1, 2, 3],
    "Web Development": [0, 1, 2, 3],
    "Machine Learning": [4, 5, 6],
    "Deep Learning": [5, 6],
    "NLP": [5, 6],
    "Statistics": [4, 5, 6],
    "HR": list(range(7)),
    "Behavioral": list(range(7)),
}
# Topic headers followed by difficulty | prompt | concepts | reference explanation.
CONTENT = """
# Python
0|Two variables refer to the same list. What happens when one calls append?|reference,mutation,copy|Both names point at the same object. Append mutates that object. A shallow copy gives the outer list independent storage.
1|How would you process a log file larger than memory in Python?|iterator,generator,memory|Iterate over the file and yield parsed records lazily. Aggregate incrementally so memory use depends on the accumulator size.
1|Why can a list default argument keep data between calls?|definition,mutable,None|Default expressions run once at function definition. Use None and allocate a new list inside each call.
2|A Python service spends most of its time waiting for HTTP. When does async help?|I/O,event loop,blocking|An event loop overlaps I/O waits. Blocking libraries stall it. Bound concurrent requests and measure saturation before adding more tasks.
# Java
0|Why should a Java service compare two input strings with equals?|reference,content,null|The identity operator compares references. String.equals compares content. Check null or use Objects.equals for nullable inputs.
1|A HashMap key changes after insertion. Why might lookup fail?|hashCode,equals,immutable|Lookup probes a bucket using hashCode and compares equals. Changing fields used by either may break retrieval. Use immutable key fields.
1|When would you put a Java resource inside try-with-resources?|AutoCloseable,exception,close|AutoCloseable resources close when the scope exits, even on an exception. This limits leaked file handles or database connections.
2|Why can a volatile counter lose increments across Java threads?|visibility,atomic,read|Volatile ensures visibility. Increment reads, adds and writes in separate steps. Use an atomic counter or synchronization for the full update.
# C/C++
0|Why does returning a pointer to a local array cause trouble?|lifetime,stack,dangling|The local array ends its lifetime on return. Its pointer is dangling. Return a value-owning container instead.
1|How can an expanding vector invalidate an iterator?|capacity,reallocation,iterator|Growth beyond capacity reallocates storage. Existing iterators can point at old storage. Reserve capacity or reacquire the iterator.
1|When is a const reference preferable to passing a C++ string by value?|copy,lifetime,mutation|A const reference avoids a copy and forbids mutation through that reference. A value gives ownership when the callee must keep the data.
2|Why give a polymorphic base class a virtual destructor?|base,derived,destructor|Deleting a derived object through a base pointer needs a virtual destructor to invoke the derived and base destructors correctly.
# OOP
0|How would you keep an account balance consistent when several methods change it?|encapsulation,validation,invariant|Keep the field private and route changes through validated methods. Check invariants on each update.
1|A checkout supports card and wallet payments. What interface would you expose?|interface,polymorphism,contract|Expose one payment contract that returns a common outcome. Implementations handle method-specific processing while callers depend on the interface.
1|When would you compose a notification sender instead of subclassing it?|composition,dependency,substitution|Inject the delivery dependency into a sender. Replacing the dependency can change delivery without inheriting implementation details.
2|A subtype rejects valid inputs of its base class. What can go wrong?|substitution,precondition,contract|A caller obeying the base contract can fail when given the subtype. Avoid strengthening preconditions or weakening promised outcomes.
# DSA
0|How would you detect duplicate student IDs in one pass?|set,membership,space|Check a set before inserting each ID. Expected linear time trades up to linear extra space for fast membership checks.
1|Why does binary search require a sorted sequence?|order,interval,midpoint|The ordered comparison at the midpoint discards an entire interval. Preserve the boundary invariant until the target is found or the interval is empty.
1|How can you find a cycle in a linked list using constant extra space?|slow,fast,pointer|Advance slow and fast pointers by one and two nodes. A meeting implies a cycle. A null fast pointer proves the path ends.
2|When should a shortest-path implementation use BFS instead of Dijkstra?|unweighted,queue,distance|For equal positive edge weights, a FIFO queue visits nodes in increasing hop distance. Variable nonnegative weights require ordering by accumulated distance.
# DBMS and SQL
0|Which join keeps students who have no submissions, and how do you count correctly?|left join,null,count|Left join students to submissions. Count a non-null submission ID so unmatched students get zero.
1|A query filters by department then sorts by score. How would you assess an index?|composite,index,plan|Try a composite index on department then score. Compare execution plans, read counts and timings against representative data, including write costs.
1|Two users reserve the final seat. Which database operations protect the invariant?|transaction,lock,atomic|Use an atomic conditional update or lock the seat in a transaction. Confirm success before committing the reservation.
2|A report changes between two reads inside one transaction. What explains this?|isolation,snapshot,commit|Read committed can use a fresh snapshot per statement. Repeatable read holds a stable snapshot subject to database semantics and retry requirements.
# Operating Systems
0|What does a context switch save and restore?|register,program counter,scheduler|The kernel saves execution state including registers and program counter, then restores another runnable task selected by the scheduler.
1|Why might adding worker threads make a CPU-bound service slower?|contention,context switch,core|Beyond available cores, scheduling overhead and contention can dominate. Profile throughput and latency across thread counts.
1|A process accesses a page absent from physical memory. What happens?|page fault,kernel,mapping|A page fault transfers control to the kernel. For a valid mapping it supplies the page and resumes the instruction.
2|How would you prevent two threads from deadlocking on two locks?|order,cycle,release|Use one global lock order to prevent a wait cycle. Minimize time holding locks and release them on all exit paths.
# Computer Networks
0|What does DNS contribute when a browser opens a named website?|hostname,IP,cache|A resolver maps a hostname to an IP address, often using cached results until their TTL expires.
1|Why can TCP deliver a byte stream correctly despite packet reordering?|sequence,acknowledgment,retransmission|Sequence numbers support reassembly. Acknowledgment and retransmission recover missing bytes before in-order delivery.
1|An HTTP request times out after reaching the server. Which retries are safe?|idempotent,side effect,key|A timeout leaves the result uncertain. Retry idempotent operations or reuse an idempotency key enforced for side effects.
2|Why can an overloaded downstream service get worse after retries are enabled?|backoff,jitter,budget|Retries add load. Use bounded exponential backoff with jitter, a retry budget and a deadline.
# Web Development
0|Why does a form need server-side validation as well as browser validation?|client,validation,server|The client can send arbitrary data. Validate types, lengths and business rules on the server before persisting a change.
1|A paginated feed repeats articles as new ones arrive. What could fix it?|cursor,order,tie|A stable cursor tracks the last sort key plus a unique tie breaker. Subsequent pages continue after that boundary.
1|How would you make a modal dialog usable with a keyboard?|focus,escape,label|Move focus into the labeled dialog, keep tab order inside, support Escape and restore focus to the opener.
2|Two editors overwrite each other's changes. How could an HTTP API help?|version,ETag,conflict|Return a version or ETag. Require the corresponding precondition on update and return a conflict or precondition failure for stale edits.
# Machine Learning
0|Why separate training and test data before fitting a scaler?|leakage,fit,transform|Fit scaler parameters on training data and transform held-out data with those parameters. Otherwise test information leaks into training.
1|A fraud classifier reports high accuracy but misses fraud. What should you inspect?|recall,precision,imbalance|Inspect class imbalance, precision and recall, and a confusion matrix. Choose a threshold using validation costs.
1|When does a random train/test split mislead for monthly sales forecasts?|time,leakage,validation|Training on future observations leaks information. Evaluate chronologically using rolling validation and features available at forecast time.
2|Your model works offline but degrades after launch. How would you investigate?|drift,distribution,labels|Check feature generation parity and distribution drift. Monitor delayed labels by cohort and compare against a fixed baseline.
# Deep Learning
0|Why do stacked linear layers need a nonlinear activation?|linear,composition,nonlinear|A composition of linear transformations remains linear. Nonlinear activations let a network express nonlinear decision boundaries.
1|Training loss falls while validation loss rises. How would you respond?|overfitting,regularization,early stopping|Verify the split then consider early stopping, regularization or augmentation. Select changes using held-out validation results.
1|Why does gradient clipping help some recurrent networks?|gradient,norm,exploding|Clipping the gradient norm bounds the size of an update during exploding gradients. It does not fix missing long-range information.
2|How can padding distort an attention layer's output?|mask,softmax,padding|Mask padding positions before softmax so attention assigns them zero probability. Carry the mask consistently through batching and pooling.
# NLP
0|Why can splitting on spaces be a poor tokenizer for skill extraction?|punctuation,token,context|Punctuation belongs to skills such as C++. Preserve meaningful tokens and use context to resolve ambiguous abbreviations.
1|Two answers use different words for the same idea. How could retrieval find both?|embedding,cosine,semantic|Encode both texts with a semantic embedding model and compare cosine similarity. Validate on labeled paraphrases and difficult negatives.
1|Why does inverse document frequency suppress very common words?|frequency,document,weight|IDF reduces the weight of terms present in many documents, allowing rarer discriminative terms to influence ranking.
2|How would you evaluate a retriever before connecting it to a generator?|relevance,recall,rank|Collect query-document relevance judgments, measure recall and reciprocal rank on held-out queries, then inspect failure cases.
# Statistics
0|Which summary helps describe income when a few values are extremely large?|median,outlier,mean|The median resists extreme values. Compare it with the mean and report quantiles to describe skew.
1|Why can a correlation between interview practice and marks mislead?|confounding,selection,causation|Motivation or prior skill can affect both variables. Correlation alone does not identify causation.
1|How would you interpret a 95 percent frequentist confidence interval?|repeated sampling,coverage,procedure|Under the sampling assumptions, intervals produced by the procedure cover the true parameter in about 95 percent of repeated samples.
2|You test many versions of a landing page independently. What statistical issue appears?|multiple comparisons,false positive,correction|Repeated comparisons inflate the chance of at least one false positive. Prespecify comparisons and control an appropriate error rate.
# HR
0|Which part of this role fits a skill you have practised, and what evidence supports that?|skill,example,role|Name one relevant skill, describe the work where you used it, and connect the outcome to the role.
1|What skill are you actively improving, and how do you check progress?|goal,practice,feedback|Describe a concrete gap, a repeatable practice routine and the evidence you use to revise it.
1|How do you decide which internship opportunity would help you learn?|criteria,example,trade-off|State your learning criteria, show how you applied them and explain one trade-off.
2|How would you explain a project setback without overstating your contribution?|ownership,limitation,learning|Separate personal contribution from team work. Describe the setback, what you changed and what remains uncertain.
# Behavioral
0|Describe a time you helped a teammate who was stuck. What changed?|situation,action,result|Set the scene, clarify your responsibility, explain the help you provided and describe the observable result.
1|Tell me about a deadline when two important tasks competed for your time.|priority,action,result|Outline the deadline, how you established priorities, who you informed and what happened.
1|Describe a disagreement about a design choice and how you resolved it.|disagreement,evidence,result|Explain the options, your role in gathering evidence and how the decision affected the team.
2|Tell me about a team decision you would change in hindsight.|decision,impact,reflection|Identify your role in the decision, its impact and the specific evidence that changed your view.
# HR
0|How would you introduce a class project to a recruiter in one minute?|project,contribution,outcome|Identify the problem and your role, then describe one observable outcome in everyday language.
0|What kind of feedback helps you learn a new tool?|feedback,example,learning|Name a specific kind of feedback, describe how you used it and identify the change it produced.
1|How would you decide whether to ask a teammate for help?|time,attempt,question|Set a time limit for independent investigation, record what you tried and ask a focused question.
1|What part of working across disciplines interests you?|role,example,communication|Connect one engineering interest to an example of working with someone from a different discipline.
1|How do you know when you have understood a new concept?|test,explain,example|Describe how you test your understanding through a fresh example or by explaining it to someone.
2|A role emphasizes a tool you have barely used. How would you discuss this?|limitation,transfer,plan|State your current exposure, identify a transferable skill and propose a concrete learning plan.
2|What would you ask a team before joining a six-month internship?|mentor,project,expectation|Ask about project scope, mentoring and how the team reviews progress, then explain why each matters.
2|How would you discuss a result when your project lacks a reliable baseline?|baseline,evidence,limitation|Explain the evidence available, qualify the claim and describe the baseline you would collect.
# Behavioral
0|Tell me about learning a tool for an unfamiliar task.|task,practice,result|Explain why you needed the tool, how you practised and what you built to check your progress.
0|Describe a time you made a group presentation clearer.|audience,action,feedback|State the audience need, describe one change you made and share the feedback or result.
1|When did you have to change your mind after seeing new evidence?|evidence,decision,result|Describe the initial decision, the evidence you reviewed and how changing course affected the work.
1|Describe a time a team requirement was unclear.|question,agreement,outcome|Explain the ambiguity, how you clarified it and what the team could do once you agreed on scope.
1|Tell me about a mistake you found after sharing your work.|impact,correction,learning|Describe the impact, how you informed the people affected and what you changed to avoid recurrence.
2|Describe giving feedback on a technically correct but hard-to-maintain solution.|feedback,example,outcome|Explain the maintenance concern, the example you offered and how the discussion affected the code.
2|Tell me about delivering a smaller solution when time ran short.|scope,trade-off,result|Describe what you retained, which trade-off you communicated and how the smaller delivery performed.
2|Describe a time different measurements suggested conflicting conclusions.|metric,decision,uncertainty|Explain why the metrics differed, what decision you supported and which uncertainty remained.
"""


def curated():
    rows = []
    for line in CONTENT.strip().splitlines():
        if line.startswith("# "):
            topic = line[2:]
            continue
        level, prompt, concepts, reference = line.split("|")
        rows.append(
            {
                "id": len(rows) + 1,
                "category": topic,
                "difficulty": LEVELS[int(level)],
                "roles": [ROLES[i] for i in TOPICS[topic]],
                "prompt": prompt,
                "concepts": concepts.split(","),
                "reference": reference,
                "rubric": topic if topic in ("HR", "Behavioral") else "Technical",
            }
        )
    return rows
