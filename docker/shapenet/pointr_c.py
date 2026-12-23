"""PoinTr-C inference (authors' released weights) without the CUDA-only extensions of PoinTr.

pointnet2_ops is replaced by plain PyTorch versions of the two functions that PoinTr calls (farthest
point sampling and gather); the chamfer/gridding extensions are only used by losses and other networks.
"""
import os
import sys
import types

import numpy as np
import torch

POINTR = os.environ.get("POINTR_DIR", "/home/user/Code/PoinTr")
WEIGHTS = os.environ.get("POINTR_WEIGHTS", "/data/PoinTr_C_final.pth")


def furthest_point_sample(xyz, npoint):
    """Same algorithm as pointnet2_ops: greedy farthest points, starting at index 0."""
    batch, n, _ = xyz.shape
    dist = torch.full((batch, n), 1e10, device=xyz.device)
    idx = torch.zeros((batch, npoint), dtype=torch.long, device=xyz.device)
    last = torch.zeros(batch, dtype=torch.long, device=xyz.device)
    rows = torch.arange(batch, device=xyz.device)
    for i in range(npoint):
        idx[:, i] = last
        delta = ((xyz - xyz[rows, last][:, None]) ** 2).sum(-1)
        dist = torch.minimum(dist, delta)
        last = dist.argmax(-1)
    return idx.int()


def gather_operation(features, idx):
    return torch.gather(features, 2, idx.long()[:, None].expand(-1, features.shape[1], -1))


def _install_shims():
    utils = types.ModuleType("pointnet2_ops.pointnet2_utils")
    utils.furthest_point_sample = furthest_point_sample
    utils.gather_operation = gather_operation
    pkg = types.ModuleType("pointnet2_ops")
    pkg.pointnet2_utils = utils
    chamfer = types.ModuleType("extensions.chamfer_dist")
    chamfer.ChamferDistanceL1 = chamfer.ChamferDistanceL2 = torch.nn.Identity
    ext = types.ModuleType("extensions")
    ext.chamfer_dist = chamfer
    models = types.ModuleType("models")  # skips models/__init__.py, which imports every network
    models.__path__ = [os.path.join(POINTR, "models")]
    sys.modules.update({"pointnet2_ops": pkg, "pointnet2_ops.pointnet2_utils": utils, "extensions": ext,
                        "extensions.chamfer_dist": chamfer, "models": models})
    if not torch.cuda.is_available():
        torch.Tensor.cuda = lambda self, *args, **kwargs: self
    if POINTR not in sys.path:
        sys.path.insert(0, POINTR)


class PoinTrC:
    def __init__(self, weights=WEIGHTS):
        _install_shims()
        from easydict import EasyDict
        from models.PoinTr import PoinTr

        # model section of cfgs/ShapeNet55_models/PoinTr.yaml
        self.net = PoinTr(EasyDict(num_pred=6144, num_query=96, knn_layer=1, trans_dim=384))
        ckpt = torch.load(weights, map_location="cpu")
        state = ckpt.get("base_model", ckpt.get("model", ckpt))
        state = {k.replace("module.", ""): v for k, v in state.items()}
        self.net.load_state_dict(state, strict=True)
        self.info = {k: ckpt[k] for k in ("epoch", "metrics", "best_metrics") if k in ckpt}
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.net.to(self.device).eval()

    @torch.no_grad()
    def predict(self, points):
        """Pred-NBV PC_Predictor.predict: normalise, sample 2048 points, complete, denormalise.

        Returns the 6144 predicted points followed by the (up to 2048) sampled input points."""
        pts = torch.as_tensor(np.asarray(points), dtype=torch.float32, device=self.device)[None]
        centre = pts.mean(1, keepdim=True)
        pts = pts - centre
        scale = pts.norm(dim=2).max()
        pts = pts / scale
        if pts.shape[1] > 2048:
            idx = furthest_point_sample(pts, 2048)
            pts = gather_operation(pts.transpose(1, 2), idx).transpose(1, 2)
        dense = self.net(pts.contiguous())[-1]
        return (dense * scale + centre)[0].cpu().numpy()
