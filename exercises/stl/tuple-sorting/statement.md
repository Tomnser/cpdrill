A school stores exam results as $n$ records `student subject score`. A student can have many
records, also several for the same subject.

Print one report line per student, students in alphabetical (ASCII) order, with:

- the student's name;
- their **best subject**: the subject of their highest score; if several records share that
  score, the alphabetically smallest subject among them;
- that highest score;
- the total of all their scores.

## Input

The first line contains $n$. Each of the next $n$ lines contains a student name, a subject and
a score.

## Output

One line per distinct student: `name best_subject best_score total`.

## Constraints

- $1 \le n \le 2 \cdot 10^5$
- Names and subjects consist of 1 to 10 lowercase letters.
- $0 \le \text{score} \le 10^9$
