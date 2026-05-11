/* global File */
/**
 * TanStack Query bundle for the attachment manager.
 *
 *  - `useAttachments(publicId)` reads the list with cache key
 *    `["attachments", publicId]`.
 *  - `useUploadAttachment(publicId)` exposes an upload mutation that
 *    forwards `onProgress` from the dropzone and invalidates the list
 *    cache on success.
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import type {
  UseMutationResult,
  UseQueryResult,
} from "@tanstack/react-query";

import { listAttachments } from "../api/listAttachments";
import {
  uploadAttachment,
  type UploadAttachmentResult,
  type UploadProgress,
} from "../api/uploadAttachment";
import type { AttachmentSummary } from "../types";

export function useAttachments(
  publicId: string,
): UseQueryResult<ReadonlyArray<AttachmentSummary>, Error> {
  return useQuery<ReadonlyArray<AttachmentSummary>, Error>({
    queryKey: ["attachments", publicId],
    queryFn: async () => {
      const result = await listAttachments(publicId);
      if (!result.ok) {
        throw new Error(`attachments-${result.error.kind}`);
      }
      return result.data;
    },
  });
}

export interface UploadVariables {
  file: File;
  onProgress?: ((progress: UploadProgress) => void) | undefined;
}

export function useUploadAttachment(
  publicId: string,
): UseMutationResult<UploadAttachmentResult, Error, UploadVariables> {
  const queryClient = useQueryClient();
  return useMutation<UploadAttachmentResult, Error, UploadVariables>({
    mutationFn: async ({ file, onProgress }) =>
      uploadAttachment(publicId, file, { onProgress }),
    onSuccess: async (result) => {
      if (result.ok) {
        await queryClient.invalidateQueries({
          queryKey: ["attachments", publicId],
        });
      }
    },
  });
}
