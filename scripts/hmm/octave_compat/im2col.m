function B = im2col(A, blk, kind)
% Minimal stand-in for MATLAB Image Processing Toolbox im2col, covering ONLY the case used by
% ldunn/glitch_hmm (colmaxf2d*.m): im2col(A, [size(A,1) M], 'sliding'). The block spans all
% rows, so it slides along columns only; column j of B is A(:, j:j+M-1)(:), j = 1..ncol-M+1
% (MATLAB's column-major order). Any other use raises an error rather than guessing.
if nargin < 3 || ~strcmp(kind, 'sliding') || blk(1) ~= size(A, 1)
  error('im2col shim: only im2col(A, [size(A,1) M], ''sliding'') is supported');
end
[K, N] = size(A); M = blk(2);
nc = N - M + 1;
idx = (1:K)' + K * (0:M-1);          % K x M linear indices of the first block
idx = idx(:) + K * (0:nc-1);          % (K*M) x nc
B = A(idx);
end
