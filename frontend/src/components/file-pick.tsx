import { FileInput, Select, Stack } from '@mantine/core'
import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'

import { api, errorMessage, type Material, type Upload } from '../lib/api'
import type { FileRef } from '../lib/file-ref'


/** One file: a course file from the list, or one's own upload. */
export function FilePick(props: {
  label: string
  accept: string
  materials: Material[]
  value: FileRef
  onChange: (ref: FileRef) => void
  uploadLabel: string
  chooseLabel: string
}) {
  const [file, setFile] = useState<File | null>(null)
  const [error, setError] = useState<string | null>(null)
  const upload = useMutation({
    mutationFn: async (f: File) => {
      const form = new FormData()
      form.append('file', f)
      return (await api.post<Upload>('/uploads', form)).data
    },
    onSuccess: (data) => {
      setError(null)
      props.onChange({ upload_id: data.id, material_key: null })
    },
    onError: (err) => setError(errorMessage(err)),
  })
  return (
    <Stack gap={4}>
      <Select
        label={props.label}
        placeholder={props.chooseLabel}
        data={props.materials.map((m) => ({ value: m.key, label: m.key }))}
        value={props.value.material_key}
        onChange={(key) => {
          setFile(null)
          props.onChange({ upload_id: null, material_key: key })
        }}
        searchable
        clearable
      />
      <FileInput
        size="xs"
        placeholder={props.uploadLabel}
        aria-label={`${props.label}: ${props.uploadLabel}`}
        accept={props.accept}
        value={file}
        onChange={(f) => {
          setFile(f)
          if (f) upload.mutate(f)
        }}
        error={error}
      />
    </Stack>
  )
}

