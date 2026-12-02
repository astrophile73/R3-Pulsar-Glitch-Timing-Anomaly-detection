function [b, ierr] = besseli(varargin)
% MATLAB-compatible overflow for Octave's besseli (task 2.7b).
% Octave 10.3 returns a COMPLEX infinity when I_nu(x) overflows (x >~ 712 for nu = 0, ierr = 2);
% MATLAB returns real +Inf. ldunn/glitch_hmm guards overflow with `log(besseli(0,kappa)) == Inf`,
% which is false for Octave's complex value, so every emission log-likelihood became -Inf.
% This wrapper only replaces overflowed entries by real +Inf and drops a zero imaginary part for
% real input; all other values are Octave's own.
[b, ierr] = builtin('besseli', varargin{:});
ovf = (ierr == 2);
if any(ovf(:))
  b(ovf) = Inf;
  if isreal(varargin{2}) && all(imag(b(:)) == 0)
    b = real(b);
  end
end
end
