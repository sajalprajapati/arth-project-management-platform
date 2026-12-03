import { useCallback, useEffect, useRef, useState } from "react";

import { extractErrorMessage } from "../services/api";

export function useAsync(asyncFunction, dependencies = [], { immediate = true } = {}) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(immediate);
  const [error, setError] = useState("");
  const mounted = useRef(true);

  useEffect(() => {
    mounted.current = true;
    return () => {
      mounted.current = false;
    };
  }, []);

  const execute = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const result = await asyncFunction();
      if (mounted.current) setData(result);
      return result;
    } catch (requestError) {
      if (mounted.current) setError(extractErrorMessage(requestError));
      return null;
    } finally {
      if (mounted.current) setLoading(false);
    }
  }, dependencies);

  useEffect(() => {
    if (immediate) execute();
  }, [execute, immediate]);

  return { data, setData, loading, error, reload: execute };
}
