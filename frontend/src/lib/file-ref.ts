/** A file a job works on: a course file from the list, or one's own upload. */
export type FileRef = { upload_id: string | null; material_key: string | null }
export const NO_FILE: FileRef = { upload_id: null, material_key: null }
export const chosen = (ref: FileRef) => Boolean(ref.upload_id || ref.material_key)

/** As a job parameter: only the field that is set. */
export const asParam = (ref: FileRef) =>
  ref.upload_id ? { upload_id: ref.upload_id } : { material_key: ref.material_key }
