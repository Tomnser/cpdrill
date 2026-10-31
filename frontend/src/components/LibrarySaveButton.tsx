import { Link } from "react-router-dom";
import type { ExerciseDetail } from "../api/client";
import { useSaveToLibrary } from "../api/queries";

interface Props {
  exercise: ExerciseDetail;
  attemptId: number;
}

/** Offered on an accepted attempt of an exercise with a `library` entry. */
export function LibrarySaveButton({ exercise, attemptId }: Props) {
  const save = useSaveToLibrary(attemptId);
  if (exercise.library === null) return null;
  const { name } = exercise.library;
  if (save.data) {
    return (
      <span className="library-saved">
        {save.data.created ? `Saved as ${name} v${save.data.version}.` : `${name} v${save.data.version} already has this code.`}{" "}
        <Link to="/library">Open the library</Link>
      </span>
    );
  }
  return (
    <>
      <button type="button" className="link-button" onClick={() => save.mutate()} disabled={save.isPending}>
        Save to library ({name})
      </button>
      {save.error && <span className="error small"> {save.error.message}</span>}
    </>
  );
}
