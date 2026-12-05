"use client";
import { useId, useState } from "react";
import styles from "./choice.module.css";

type Props = {
  options: string[];
  correct: number;
  explanation: string;
  onGrade?: (index: number) => void;
  legend?: string;
};
export default function ChoiceQuestion({
  options,
  correct,
  explanation,
  onGrade,
  legend = "Choose the best answer",
}: Props) {
  const name = useId();
  const [pick, setPick] = useState<number>();
  const [graded, setGraded] = useState(false);
  return (
    <div className={styles.quiz}>
      <fieldset disabled={graded}>
        <legend>{legend}</legend>
        {options.map((text, i) => (
          <label
            key={text}
            className={
              graded && i === correct
                ? styles.correct
                : graded && pick === i
                  ? styles.wrong
                  : undefined
            }
          >
            <input
              type="radio"
              name={name}
              checked={pick === i}
              onChange={() => setPick(i)}
            />
            <b>{String.fromCharCode(65 + i)}</b>
            <span>{text}</span>
          </label>
        ))}
      </fieldset>
      {graded ? (
        <div role="status">
          <strong>
            {pick === correct
              ? "Correct!"
              : "Correct answer: " + String.fromCharCode(65 + correct)}
          </strong>
          <p>{explanation}</p>
        </div>
      ) : (
        <button
          type="button"
          disabled={pick === undefined}
          onClick={() => {
            if (pick !== undefined) {
              setGraded(true);
              onGrade?.(pick);
            }
          }}
        >
          Check answer
        </button>
      )}
    </div>
  );
}
