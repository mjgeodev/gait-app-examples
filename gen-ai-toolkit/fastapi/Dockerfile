FROM python:3.13.7-slim AS builder

ENV PIP_NO_CACHE_DIR=1 PIP_ROOT_USER_ACTION=ignore LANG=C.UTF-8

# Install into a venv so the runtime COPY/cleanup paths are version-agnostic
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

WORKDIR /build
COPY fastapi/requirements.txt .
# Copy the latest wheel from dist/.
# Prefer a platform-specific (Nuitka-compiled) Linux wheel matching the
# container's Python version and architecture; fall back to the pure-Python
# wheel when no binary is available.  The grep filters by interpreter tag
# (e.g. cp313), ABI variant, and linux/manylinux + arch so incompatible
# wheels (wrong Python, macOS, Windows) are never selected.
# sort -rV = reverse version-sort
RUN --mount=type=bind,source=dist,target=/tmp/dist \
      ARCH=$(uname -m) && \
      PYTAG=cp$(python3 -c "import sys; print(f'{sys.version_info.major}{sys.version_info.minor}')") && \
      WHL=$(ls /tmp/dist/gen_ai_toolkit-*.whl 2>/dev/null \
            | grep -E -- "-${PYTAG}-${PYTAG}[^-]*-(many)?linux[^.]*.${ARCH}" \
            | sort -rV | head -1 || true) && \
      if [ -z "$WHL" ]; then \
        WHL=$(ls /tmp/dist/gen_ai_toolkit-*-py3-none-any.whl 2>/dev/null | sort -rV | head -1); \
      fi && \
      if [ -z "$WHL" ]; then \
        echo "ERROR: No compatible wheel found in dist/ (need ${PYTAG} linux/${ARCH} or py3-none-any)" >&2; \
        ls /tmp/dist/*.whl 2>/dev/null >&2 || echo "  (dist/ contains no .whl files)" >&2; \
        exit 1; \
      fi && \
      echo "Selected wheel: $WHL" && \
      cp "$WHL" .

RUN pip install --upgrade "pip==26.0.1"
# Install CPU-only PyTorch first (separate to avoid resolver conflicts with unstructured[pdf])
RUN pip install "torch==2.11.0" "torchvision==0.26.0" --index-url https://download.pytorch.org/whl/cpu
RUN pip install --prefer-binary -r requirements.txt
# Chainlit + unstructured[pdf] installed separately to avoid resolution-too-deep
RUN pip install --prefer-binary "chainlit==2.10.0" "unstructured[pdf]==0.21.5"
# Add project specific dependencies here, e.g., for s3fs, postgres, adlfs.
RUN pip install "$(ls gen_ai_toolkit-*.whl | head -1)[fastapi]"

# Copy latest version of built react apps from react-dist folder
RUN --mount=type=bind,source=react-dist,target=/tmp/react-dist \
    mkdir -p /gait/fastapi/admin/dist && \
    mkdir -p /gait/fastapi/webapp-react/dist && \
    cd /tmp/react-dist && \
    tar -xzf admin-build.tar.gz -C /gait/fastapi/admin/dist/ && \
    tar -xzf webapp-react-build.tar.gz -C /gait/fastapi/webapp-react/dist/

# Pre-download embedding model in builder stage for better caching
COPY fastapi/load_emb_model.py .
COPY fastapi/settings.json .
# Disable below to load the model at run time, will be slower start up time :-(
# But will make the image smaller :-)
RUN python load_emb_model.py && \
    mkdir -p /cache && \
    mv /root/.cache/huggingface /cache/ 2>/dev/null || true

# Clean up the venv while still in the builder so the bytes never enter the runtime image
RUN SP=/opt/venv/lib/python*/site-packages && \
    rm -rf $SP/*/tests \
           $SP/*/test \
           $SP/*/__pycache__ \
           $SP/*.dist-info/RECORD \
           $SP/pip* \
           $SP/setuptools* \
           $SP/wheel* \
           /opt/venv/bin/pip* \
           /opt/venv/bin/wheel* \
           /opt/venv/bin/easy_install* \
           /opt/venv/bin/activate* && \
    rm -rf $SP/torch/test \
           $SP/torch/include \
           $SP/torch/share \
           $SP/torchvision/test \
           $SP/transformers/tests \
           $SP/numpy/tests \
           $SP/scipy/tests 2>/dev/null || true && \
    find $SP -name "*.pyc" -delete && \
    find $SP -name "*.pyo" -delete && \
    find $SP -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

# Remove documentation and examples from packages
#RUN SP=/opt/venv/lib/python*/site-packages && \
#    find $SP -type d -name "examples" -exec rm -rf {} + 2>/dev/null || true && \
#    find $SP -type d -name "docs" -exec rm -rf {} + 2>/dev/null || true && \
#    find $SP -name "*.md" -delete 2>/dev/null || true && \
#    find $SP -name "*.txt" -type f -size +100k -delete 2>/dev/null || true

# Runtime stage
FROM python:3.13.7-slim
ENV LANG=C.UTF-8 VIRTUAL_ENV=/opt/venv PATH="/opt/venv/bin:$PATH" HF_HOME=/gait/.cache/huggingface

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /gait
COPY --from=builder /opt/venv /opt/venv
# Comment out to load the model at run time (slower start, smaller image)
COPY --from=builder /cache/huggingface /gait/.cache/huggingface
COPY fastapi /gait/fastapi
# Overlay React assets extracted from tarballs in the builder stage
COPY --from=builder /gait/fastapi/admin/dist /gait/fastapi/admin/dist
COPY --from=builder /gait/fastapi/webapp-react/dist /gait/fastapi/webapp-react/dist
COPY graphs /gait/graphs
COPY skills /gait/skills

# Create data directory (may be overridden by a bind mount / volume at runtime)
RUN mkdir -p /data
# COPY data/* /data/

# Create a non-root user and switch to it for security
RUN adduser --system --no-create-home gait && \
    chown -R gait /gait /data
USER gait

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"]
WORKDIR /gait/fastapi
CMD ["fastapi", "run", "main.py", "--port", "8000", "--host", "0.0.0.0", "--app", "app"]
