#pragma once
// Auto-generated VOC classifier (Cardamom vs Mushroom)
// Feature order: mean, median, std, min, max, range, cv, skewness, kurtosis, slope

namespace Eloquent { namespace ML { namespace Port {
class RandomForest {
public:
    uint8_t lastVotes[2] = {0};  // vote counts from last prediction

    // Predict class index (0=Cardamom, 1=Mushroom)
    int predict(float *x) {
        uint8_t votes[2] = {0};
                // tree #1
                if (x[4] <= -0.311444f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #2
                if (x[3] <= -0.290483f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #3
                if (x[5] <= -0.439867f) {
                    if (x[1] <= -0.062377f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                } else {
                    if (x[1] <= -0.313586f) {
                        votes[0] += 1;
                    } else {
                        if (x[1] <= 0.491100f) {
                            votes[1] += 1;
                        } else {
                            votes[1] += 1;
                        }
                    }
                }
                // tree #4
                if (x[0] <= -0.299364f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #5
                if (x[1] <= -0.293262f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #6
                if (x[0] <= -0.296839f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #7
                if (x[3] <= -0.310576f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #8
                if (x[0] <= -0.296839f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #9
                if (x[1] <= -0.293262f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #10
                if (x[4] <= -0.308538f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #11
                if (x[0] <= -0.296839f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #12
                if (x[4] <= -0.308538f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #13
                if (x[0] <= -0.295481f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #14
                if (x[0] <= -0.297865f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #15
                if (x[1] <= -0.293262f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #16
                if (x[1] <= -0.286350f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #17
                if (x[0] <= -0.297819f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #18
                if (x[1] <= -0.293262f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #19
                if (x[4] <= -0.292703f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #20
                if (x[4] <= -0.309664f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #21
                if (x[1] <= -0.293612f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #22
                if (x[5] <= -0.614892f) {
                    votes[0] += 1;
                } else {
                    if (x[4] <= -0.316481f) {
                        votes[0] += 1;
                    } else {
                        if (x[1] <= 0.484188f) {
                            votes[1] += 1;
                        } else {
                            votes[1] += 1;
                        }
                    }
                }
                // tree #23
                if (x[4] <= -0.309832f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #24
                if (x[1] <= -0.281063f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #25
                if (x[2] <= -0.454304f) {
                    if (x[0] <= -0.058484f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                } else {
                    if (x[0] <= -0.301180f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                }
                // tree #26
                if (x[4] <= -0.291287f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #27
                if (x[3] <= -0.308979f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #28
                if (x[5] <= -0.439221f) {
                    if (x[0] <= -0.094985f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                } else {
                    if (x[0] <= -0.327559f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                }
                // tree #29
                if (x[1] <= -0.284861f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #30
                if (x[5] <= -0.391650f) {
                    if (x[1] <= -0.195384f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                } else {
                    votes[1] += 1;
                }
                // tree #31
                if (x[3] <= -0.308351f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #32
                if (x[1] <= -0.284861f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #33
                if (x[2] <= -0.450034f) {
                    if (x[2] <= -0.628995f) {
                        votes[0] += 1;
                    } else {
                        if (x[9] <= -0.088024f) {
                            votes[1] += 1;
                        } else {
                            votes[0] += 1;
                        }
                    }
                } else {
                    if (x[0] <= -0.324888f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                }
                // tree #34
                if (x[1] <= -0.293262f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #35
                if (x[0] <= -0.295481f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #36
                if (x[6] <= -0.311861f) {
                    if (x[4] <= -0.217704f) {
                        if (x[4] <= -1.181259f) {
                            votes[0] += 1;
                        } else {
                            votes[0] += 1;
                        }
                    } else {
                        votes[1] += 1;
                    }
                } else {
                    if (x[3] <= -0.313601f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                }
                // tree #37
                if (x[2] <= -0.450034f) {
                    if (x[3] <= -0.035197f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                } else {
                    if (x[0] <= -0.324888f) {
                        votes[0] += 1;
                    } else {
                        if (x[0] <= 0.485118f) {
                            votes[1] += 1;
                        } else {
                            votes[1] += 1;
                        }
                    }
                }
                // tree #38
                if (x[0] <= -0.296839f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #39
                if (x[4] <= -0.308538f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #40
                if (x[4] <= -0.275982f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #41
                if (x[2] <= -0.628995f) {
                    votes[0] += 1;
                } else {
                    if (x[1] <= -0.320498f) {
                        votes[0] += 1;
                    } else {
                        votes[1] += 1;
                    }
                }
                // tree #42
                if (x[3] <= -0.311204f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #43
                if (x[0] <= -0.296839f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #44
                if (x[0] <= -0.296839f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #45
                if (x[0] <= -0.297819f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #46
                if (x[1] <= -0.286350f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #47
                if (x[3] <= -0.310576f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #48
                if (x[1] <= -0.293584f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #49
                if (x[1] <= -0.293599f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
                // tree #50
                if (x[0] <= -0.296839f) {
                    votes[0] += 1;
                } else {
                    votes[1] += 1;
                }
        uint8_t best = 0;
        for (uint8_t i = 1; i < 2; i++)
            if (votes[i] > votes[best]) best = i;
        lastVotes[0] = votes[0];
        lastVotes[1] = votes[1];
        return best;
    }

    const char* className(int idx) {
        switch(idx) {
            case 0: return "Cardamom";
            case 1: return "Mushroom";
            default: return "Unknown";
        }
    }

    // StandardScaler parameters
    void scaleFeatures(float *x) {
        static const float mean[] = {78136.239994f, 78108.637120f, 302.776606f, 77609.986868f, 78604.485212f, 978.627393f, 0.003197f, -0.016007f, -0.622515f, 28.553347f};
        static const float scale[] = {48571.521125f, 48545.236772f, 304.612538f, 48182.014621f, 48935.182099f, 958.323229f, 0.002208f, 0.580481f, 0.775704f, 118.119337f};
        for (int i = 0; i < 10; i++)
            x[i] = (x[i] - mean[i]) / scale[i];
    }
};
}}} // namespace
