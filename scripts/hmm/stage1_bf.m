function stage1_bf(listfile)
% First stage of seq_glitch_det (ldunn/glitch_hmm): ln Bayes factor for ONE glitch in each
% TOA gap k = 2 .. N-1 against no glitch, for every working directory listed in listfile.
% Inputs per directory (written by run_hmm_stage1.py, as in hmm_wrapper/run_hmm.py):
% params.txt (f_fiducial, fd_fiducial [sign-flipped as in the wrapper], fdd_fiducial, sigma),
% freqs.dat, fdots.dat, zs.dat, kappas.dat. Optional gaps.txt: MATLAB gap indices to evaluate
% (default: all, 2..N-1). Output: lnbf.dat (NaN where not evaluated).
global f_fiducial fd_fiducial fdd_fiducial sigma kappa_per_toa
dirs = strsplit(strtrim(fileread(listfile)), "\n");
for i = 1:numel(dirs)
  w = strtrim(dirs{i});
  p = load([w '/params.txt']);
  f_fiducial = p(1); fd_fiducial = p(2); fdd_fiducial = p(3); sigma = p(4);
  freqs = load([w '/freqs.dat']); fdots = load([w '/fdots.dat']);
  zs = load([w '/zs.dat']); kappa_per_toa = load([w '/kappas.dat']);
  [~, ~, alpha0, ~, evidence0, lik] = HMM_Pulse_3dcol(zs, freqs', fdots', []);
  N = length(zs); E0 = evidence0(end); lnbf = nan(1, N);
  ks = 2:N-1;
  if exist([w '/gaps.txt'], 'file'), ks = load([w '/gaps.txt']); ks = ks(:)'; end
  for k = ks
    [~, ev] = HMM_Pulse_3dcol_seq(zs, freqs', fdots', [k], alpha0, evidence0, lik, k);
    lnbf(k) = ev(end) - E0;
  end
  fid = fopen([w '/lnbf.dat'], 'w'); fprintf(fid, '%.10g\n', lnbf); fclose(fid);
end
end
